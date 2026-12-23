const { default: makeWASocket, useMultiFileAuthState, DisconnectReason } = require('@whiskeysockets/baileys');
const QRCode = require('qrcode');
const fs = require('fs');
const path = require('path');
const axios = require('axios');
const pino = require('pino');

const AUTH_DIR = path.join(__dirname, 'auth_info_baileys');
const QR_PATH = path.join(__dirname, 'qr.png');
const QR_TXT_PATH = path.join(__dirname, 'qr_base64.txt');

const { exec, execFile } = require('child_process');
const crypto = require('crypto');
const util = require('util');
const execPromise = util.promisify(exec);
const execFilePromise = util.promisify(execFile);

const chatHistories = {};

async function connectToWhatsApp() {
    const { state, saveCreds } = await useMultiFileAuthState(AUTH_DIR);
    
    const sock = makeWASocket({
        auth: state,
        logger: pino({ level: 'silent' }),
        printQRInTerminal: true
    });

    sock.ev.on('connection.update', async (update) => {
        const { connection, lastDisconnect, qr } = update;
        
        if (qr) {
            console.log('New QR Code generated');
            try {
                const qrBase64 = await QRCode.toDataURL(qr);
                fs.writeFileSync(QR_TXT_PATH, qrBase64);
                await QRCode.toFile(QR_PATH, qr);
            } catch (err) {
                console.error("Error generating QR files:", err);
            }
        }

        if (connection === 'close') {
            const statusCode = lastDisconnect?.error?.output?.statusCode;
            const errMsg = lastDisconnect?.error?.message || lastDisconnect?.error || 'unknown';
            const shouldReconnect = statusCode !== DisconnectReason.loggedOut;
            const isDnsErr = String(errMsg).includes('EAI_AGAIN');
            console.log('Connection closed due to', errMsg, ', reconnecting:', shouldReconnect);
            const retryDelay = isDnsErr ? 6000 : 3000;
            if (shouldReconnect) {
                setTimeout(connectToWhatsApp, retryDelay);
            } else {
                console.log('Logged out. Clearing auth directory and restarting.');
                try {
                    fs.rmSync(AUTH_DIR, { recursive: true, force: true });
                } catch (e) {}
                setTimeout(connectToWhatsApp, retryDelay);
            }
        } else if (connection === 'open') {
            console.log('WhatsApp connection successfully opened!');
            try {
                if (fs.existsSync(QR_PATH)) fs.unlinkSync(QR_PATH);
                if (fs.existsSync(QR_TXT_PATH)) fs.unlinkSync(QR_TXT_PATH);
            } catch (e) {}
        }
    });

    sock.ev.on('creds.update', saveCreds);

    sock.ev.on('messages.upsert', async m => {
        if (m.type === 'notify') {
            for (const msg of m.messages) {
                // Rule 1 & 2 & 3: Only direct DMs, not from me, not group, not status
                if (msg.key.fromMe) continue;
                const jid = msg.key.remoteJid;
                if (!jid || jid.endsWith('@g.us') || jid === 'status@broadcast') {
                    continue;
                }

                // Check text and captions
                const messageContent = msg.message;
                if (!messageContent) continue;

                let text = messageContent.conversation || 
                           messageContent.extendedTextMessage?.text ||
                           messageContent.imageMessage?.caption ||
                           messageContent.videoMessage?.caption ||
                           messageContent.documentMessage?.caption ||
                           "";

                text = text.trim();
                if (!text) continue;

                // Check if this is a reply to another message (Quoted Message)
                let quotedText = "";
                const contextInfo = messageContent.extendedTextMessage?.contextInfo;
                if (contextInfo && contextInfo.quotedMessage) {
                    const q = contextInfo.quotedMessage;
                    quotedText = q.conversation || 
                                 q.extendedTextMessage?.text || 
                                 q.imageMessage?.caption || 
                                 q.videoMessage?.caption || 
                                 "";
                }

                let fullCommand = text;
                if (quotedText) {
                    console.log(`[WhatsApp] ${jid} replied to quoted: "${quotedText.slice(0, 50)}..." with: "${text}"`);
                    fullCommand = `[Replying to quoted message: "${quotedText}"]\n${text}`;
                } else {
                    console.log(`Direct DM from ${jid}: ${text}`);
                }

                try {
                    // Send typing indicator
                    try {
                        await sock.sendPresenceUpdate('composing', jid);
                    } catch (e) {}

                    // Maintain conversation history for this JID
                    if (!chatHistories[jid]) chatHistories[jid] = [];
                    const history = chatHistories[jid].slice(-10);

                    // Immediate acknowledgement for presentation launch
                    const isRunProject = text.startsWith('/run') || text.toLowerCase().startsWith('run project');
                    if (isRunProject) {
                        try {
                            await sock.sendMessage(jid, { 
                                text: "🚀 *Stark Protocol Initialized, Sir.*\n\nAllocating Workspace 2, activating virtual environment, and compiling Unit V Django framework. Stand by for live deployment..." 
                            }, { quoted: msg });
                        } catch (ackErr) {}
                    }

                    // Call the main LUNA Command executor with auto-switching provider
                    let data = null;
                    try {
                        const response = await axios.post('http://localhost:3000/api/luna/command', {
                            command: fullCommand,
                            history: history,
                            activeView: "chat",
                            activeProvider: "auto"
                        }, { timeout: 45000 });
                        data = response.data;
                    } catch (apiErr) {
                        console.warn("[WhatsApp] Primary API unreachable, trying direct macro fallback:", apiErr.message);
                        try {
                            const rootDir = path.resolve(__dirname, '../../..');
                            const macroScript = path.join(rootDir, 'scripts', 'luna_macro.py');
                            const venvPy = path.join(rootDir, 'venv', 'bin', 'python');
                            const pyExec = fs.existsSync(venvPy) ? venvPy : 'python3';
                            const { stdout } = await execFilePromise(pyExec, [macroScript, text], { timeout: 15000 });
                            if (stdout && stdout.trim().startsWith('{')) {
                                data = JSON.parse(stdout);
                            }
                        } catch (mErr) {
                            console.error("[WhatsApp] Direct macro fallback also failed:", mErr.message);
                        }
                    }

                    if (data && data.speech) {
                        console.log(`Replying to ${jid} with: ${data.speech}`);

                        // Update local conversation history
                        chatHistories[jid].push({ role: "user", content: text });
                        chatHistories[jid].push({ role: "model", content: data.speech });
                        if (chatHistories[jid].length > 20) {
                            chatHistories[jid] = chatHistories[jid].slice(-20);
                        }

                        // Send image if provided (e.g. /screenshot macro)
                        if (data.imagePath && fs.existsSync(data.imagePath)) {
                            try {
                                await sock.sendMessage(jid, {
                                    image: { url: data.imagePath },
                                    caption: data.speech
                                }, { quoted: msg });
                            } catch (imgErr) {
                                console.error("[WhatsApp] Error sending image, falling back to text:", imgErr.message);
                                await sock.sendMessage(jid, { text: data.speech }, { quoted: msg });
                            }
                        } else {
                            // Send text reply linked to the original message
                            await sock.sendMessage(jid, { text: data.speech }, { quoted: msg });
                        }

                        // Call TTS generation endpoint to get audio stream
                        const textForTts = data.voiceSpeech || data.speech.replace(/[*_#`~]/g, '').replace(/https?:\/\/\S+/g, 'link');
                        try {
                            const ttsResponse = await axios.post('http://localhost:3000/api/tts', {
                                text: textForTts,
                                provider: 'edge',
                                voiceId: 'en-US-AriaNeural'
                            }, { responseType: 'arraybuffer', timeout: 25000 });

                            const audioBuf = Buffer.from(ttsResponse.data);
                            const isWav = audioBuf.length >= 12 && audioBuf.slice(0, 4).toString() === 'RIFF' && audioBuf.slice(8, 12).toString() === 'WAVE';
                            const id = crypto.randomUUID();
                            const srcPath = path.join(__dirname, `reply_${id}.${isWav ? 'wav' : 'mp3'}`);
                            const oggPath = path.join(__dirname, `reply_${id}.ogg`);
                            fs.writeFileSync(srcPath, audioBuf);

                            // Convert audio to WhatsApp-compliant Opus OGG so audio plays properly on receiver
                            let voiceSent = false;
                            try {
                                await execFilePromise('ffmpeg', ['-y', '-i', srcPath, '-c:a', 'libopus', '-b:a', '32k', '-vbr', 'on', oggPath], { timeout: 20000 });
                                if (fs.existsSync(oggPath) && fs.statSync(oggPath).size > 0) {
                                    await sock.sendMessage(jid, {
                                        audio: { url: oggPath },
                                        mimetype: 'audio/ogg; codecs=opus',
                                        ptt: true
                                    }, { quoted: msg });
                                    voiceSent = true;
                                }
                            } catch (convErr) {
                                console.warn("[WhatsApp] FFmpeg Opus conversion note:", convErr.message);
                            }

                            // Fallback: send original audio without PTT if ffmpeg failed
                            if (!voiceSent) {
                                await sock.sendMessage(jid, {
                                    audio: { url: srcPath },
                                    mimetype: isWav ? 'audio/wav' : 'audio/mpeg',
                                    ptt: false
                                }, { quoted: msg });
                            }

                            // Clean up temporary audio files
                            setTimeout(() => {
                                try {
                                    if (fs.existsSync(srcPath)) fs.unlinkSync(srcPath);
                                    if (fs.existsSync(oggPath)) fs.unlinkSync(oggPath);
                                } catch (e) {}
                            }, 8000);
                        } catch (ttsErr) {
                            console.warn("[WhatsApp] TTS generation note:", ttsErr.message);
                        }

                        // Schedule shutdown if requested by /off or /shutdown
                        if (data.scheduleShutdown) {
                            console.log("[WhatsApp] Executing scheduled system shutdown in 5 seconds...");
                            setTimeout(async () => {
                                try {
                                    await execPromise('systemctl poweroff || loginctl poweroff');
                                } catch (pErr) {
                                    console.error("[WhatsApp] Poweroff error:", pErr.message);
                                }
                            }, 5000);
                        }
                    }
                } catch (err) {
                    console.error('Error replying to WhatsApp JID', jid, err.message);
                } finally {
                    try {
                        await sock.sendPresenceUpdate('paused', jid);
                    } catch (e) {}
                }
            }
        }
    });
}

connectToWhatsApp().catch(err => console.error("Critical error in WhatsApp client:", err));
