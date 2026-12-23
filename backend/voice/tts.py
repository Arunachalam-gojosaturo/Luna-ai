import os
import uuid
import re
import edge_tts
import httpx

def apply_arunachalam_pronunciation(text: str) -> str:
    """
    ARUNACHALAM NAME PRONUNCIATION PROTOCOL
    
    When Luna speaks Arunachalam's name using Text-to-Speech (Edge TTS / ElevenLabs),
    the name is pronounced phonetically as 'Aru-naa-cha-lam'.
    
    Automatically detects variations:
    - Arunachalam
    - ARUNACHALAM
    - Arunachalam's
    - Arunachalam.
    
    Replaces them internally strictly for speech generation without altering
    written text in the UI, chat history, logs, or memory.
    """
    if not text:
        return ""
    # Possessive: Arunachalam's / ARUNACHALAM'S -> Aru-naa-cha-lam's
    formatted = re.sub(r"\bArunachalam('s|\u2019s)\b", r"Aru-naa-cha-lam\1", text, flags=re.IGNORECASE)
    # Base name with word boundary
    formatted = re.sub(r"\bArunachalam\b", "Aru-naa-cha-lam", formatted, flags=re.IGNORECASE)
    return formatted

import asyncio
import io
import tempfile
import threading

_kokoro_instance = None
_kokoro_lock = threading.Lock()

def get_kokoro():
    global _kokoro_instance
    if _kokoro_instance is not None:
        return _kokoro_instance

    with _kokoro_lock:
        if _kokoro_instance is not None:
            return _kokoro_instance

        xdg_data = os.environ.get("XDG_DATA_HOME") or os.path.expanduser("~/.local/share")
        candidate_model_dirs = [
            os.getenv("KOKORO_MODELS_DIR", ""),
            os.path.join(xdg_data, "luna-ai", "models"),
            os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "models"),
        ]

        model_path = os.getenv("KOKORO_MODEL_PATH", "")
        voices_path = os.getenv("KOKORO_VOICES_PATH", "")

        if not (model_path and os.path.exists(model_path)):
            for d in candidate_model_dirs:
                if d and os.path.isdir(d):
                    p = os.path.join(d, "kokoro-v1.0.onnx")
                    if os.path.exists(p):
                        model_path = p
                        break

        if not (voices_path and os.path.exists(voices_path)):
            for d in candidate_model_dirs:
                if d and os.path.isdir(d):
                    p = os.path.join(d, "voices-v1.0.bin")
                    if os.path.exists(p):
                        voices_path = p
                        break

        if model_path and voices_path and os.path.exists(model_path) and os.path.exists(voices_path):
            try:
                from kokoro_onnx import Kokoro
                _kokoro_instance = Kokoro(model_path, voices_path)
                print(f"[TTS] Kokoro-ONNX Offline TTS Engine initialized ({model_path}).")
            except Exception as e:
                print(f"[TTS] Failed to initialize Kokoro-ONNX: {e}")

    return _kokoro_instance

def _kokoro_lang_for_voice(voice: str) -> str:
    v = (voice or "").lower()
    if v.startswith(("bf_", "bm_")):
        return "en-gb"
    if v.startswith(("jf_", "jm_")):
        return "ja"
    if v.startswith(("zf_", "zm_")):
        return "cmn"
    if v.startswith(("ef_", "em_")):
        return "es"
    if v.startswith(("ff_", "fm_")):
        return "fr-fr"
    if v.startswith(("hf_", "hm_")):
        return "hi"
    if v.startswith(("if_", "im_")):
        return "it"
    if v.startswith(("pf_", "pm_")):
        return "pt-br"
    return "en-us"

def generate_kokoro_tts_bytes(text: str, voice: str = "af_bella", speed: float = 1.0) -> bytes:
    kokoro = get_kokoro()
    if not kokoro:
        raise RuntimeError(
            "Kokoro-ONNX model files (kokoro-v1.0.onnx, voices-v1.0.bin) not found. "
            "Install them to ~/.local/share/luna-ai/models or set KOKORO_MODELS_DIR."
        )
    import soundfile as sf
    selected_voice = voice or "af_bella"
    samples, sample_rate = kokoro.create(
        text,
        voice=selected_voice,
        speed=speed,
        lang=_kokoro_lang_for_voice(selected_voice),
    )
    buf = io.BytesIO()
    sf.write(buf, samples, sample_rate, format="WAV")
    return buf.getvalue()

def detect_audio_format(audio_bytes: bytes) -> tuple[str, str]:
    """Return (media_type, extension) inferred from audio magic bytes."""
    if audio_bytes[:4] == b"RIFF" and audio_bytes[8:12] == b"WAVE":
        return ("audio/wav", "wav")
    if audio_bytes[:4] == b"OggS":
        return ("audio/ogg", "ogg")
    return ("audio/mpeg", "mp3")

async def generate_tts(req) -> bytes:
    text = getattr(req, "text", "") or ""
    tts_text = apply_arunachalam_pronunciation(text)
    provider = (getattr(req, "provider", "edge") or "edge").lower()
    voice_id = getattr(req, "voiceId", None) or ""
    speed = float(getattr(req, "speed", 1.0) or 1.0)
    pitch = float(getattr(req, "pitch", 1.0) or 1.0)
    el_key = getattr(req, "elevenLabsApiKey", None)

    # 1. Explicit Kokoro / Offline TTS requested
    if provider in ["kokoro", "offline"]:
        return await asyncio.to_thread(generate_kokoro_tts_bytes, tts_text, voice_id or "af_bella", speed)

    # 2. ElevenLabs
    if provider == "elevenlabs" and el_key:
        try:
            headers = {
                "Accept": "audio/mpeg",
                "Content-Type": "application/json",
                "xi-api-key": el_key
            }
            data = {
                "text": tts_text,
                "model_id": "eleven_monolingual_v1",
                "voice_settings": {"stability": 0.5, "similarity_boost": 0.5}
            }
            async with httpx.AsyncClient(timeout=30.0) as client:
                res = await client.post(
                    f"https://api.elevenlabs.io/v1/text-to-speech/{voice_id or 'EXAVITQu4vr4xnSDxMaL'}",
                    headers=headers,
                    json=data
                )
                if not res.is_success:
                    raise ValueError(f"ElevenLabs API error: {res.status_code} - {res.text}")
                return res.content
        except Exception as el_err:
            print(f"[TTS] ElevenLabs failed: {el_err}, attempting fallback...")

    # 3. Default Online Edge-TTS with Auto-Switch to Kokoro-ONNX Offline
    fd, tmp_file = tempfile.mkstemp(prefix="luna-tts-", suffix=".mp3")
    os.close(fd)
    try:
        voice = voice_id or "en-US-AriaNeural"
        rate_delta = int((speed - 1.0) * 100)
        pitch_delta = int((pitch - 1.0) * 50)
        rate_str = f"{rate_delta:+d}%"
        pitch_str = f"{pitch_delta:+d}Hz"

        max_retries = 2
        for attempt in range(max_retries):
            try:
                try:
                    communicate = edge_tts.Communicate(tts_text, voice, rate=rate_str, pitch=pitch_str)
                except ValueError:
                    voice = "en-US-AriaNeural"
                    communicate = edge_tts.Communicate(tts_text, voice, rate=rate_str, pitch=pitch_str)
                await communicate.save(tmp_file)
                break
            except Exception as e:
                if attempt == max_retries - 1:
                    raise e
                await asyncio.sleep(0.5)

        with open(tmp_file, "rb") as f:
            audio_data = f.read()
        return audio_data
    except Exception as edge_err:
        print(f"[TTS] Online Edge-TTS unavailable ({edge_err}). Auto-switching to Offline Kokoro-ONNX TTS...")
        try:
            return await asyncio.to_thread(generate_kokoro_tts_bytes, tts_text, "af_bella", speed)
        except Exception as kokoro_err:
            raise ValueError(f"TTS generation failed (Edge-TTS: {edge_err} | Kokoro-ONNX: {kokoro_err})")
    finally:
        if os.path.exists(tmp_file):
            os.remove(tmp_file)
