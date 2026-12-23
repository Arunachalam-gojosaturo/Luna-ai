import datetime
import os
from typing import Any
from fastapi import APIRouter, File, Request, UploadFile
from fastapi.responses import JSONResponse, Response, StreamingResponse, FileResponse
from pydantic import BaseModel

from backend.core.brain import LunaBrain
from backend.voice.tts import detect_audio_format, generate_tts
from backend.voice.stt import transcribe_audio, transcribe_local_audio
from backend.agents.linux_agent import LinuxAgent
from backend.api.agents import router as agents_router
from backend.memory.chat_history import chat_history_db

router = APIRouter()
router.include_router(agents_router)
brain = LunaBrain()
system_agent = LinuxAgent()

@router.get("/health")
async def health():
    return {
        "status": "ok",
        "geminiEnabled": bool(os.getenv("GEMINI_API_KEY")),
        "timestamp": datetime.datetime.now().isoformat()
    }

class CommandRequest(BaseModel):
    command: str
    activeView: str = ""
    deviceStates: Any = []
    history: list = []
    groqKey: str = ""
    geminiKey: str = ""
    openRouterKey: str = ""
    githubToken: str = ""
    nvidiaKey: str = ""
    cerebrasKey: str = ""
    bazaarlinkKey: str = ""
    togetherKey: str = ""
    cohereKey: str = ""
    openaiKey: str = ""
    modelSelection: str = ""
    activeProvider: str = "auto"
    isLocalLlm: bool = False
    localLlmUrl: str = ""
    localLlmModel: str = ""
    openClawApiKey: str = ""
    openClawUrl: str = ""


@router.post("/luna/command")
async def luna_command(req: CommandRequest):
    return await brain.process_request_json(req)

@router.get("/history")
async def get_history(session_id: str = "default"):
    return chat_history_db.get_history(session_id)

@router.post("/history/clear")
async def clear_history(session_id: str = "default"):
    chat_history_db.clear_history(session_id)
    return {"status": "cleared"}

class ExecuteRequest(BaseModel):
    sysCommand: str
    category: str = "RAW_COMMAND"

@router.post("/luna/execute")
async def luna_execute(req: ExecuteRequest):
    return await system_agent.execute(req.sysCommand, req.category)

class TTSRequest(BaseModel):
    text: str
    provider: str = "edge"
    voiceId: str = ""
    elevenLabsApiKey: str = ""
    speed: float = 1.0
    pitch: float = 1.0

@router.post("/tts")
async def tts(req: TTSRequest):
    audio_data = await generate_tts(req)
    media_type, _ = detect_audio_format(audio_data)
    return Response(content=audio_data, media_type=media_type)

@router.post("/tts/play_local")
async def tts_play_local(req: TTSRequest):
    import asyncio, tempfile, os
    from backend.core.voice_agent import voice_agent

    audio_data = await generate_tts(req)
    _, ext = detect_audio_format(audio_data)
    voice_agent.set_speaking(True)
    try:
        with tempfile.NamedTemporaryFile(suffix=f".{ext}", delete=False) as f:
            f.write(audio_data)
            tmp_name = f.name

        def play_audio():
            import subprocess
            import shutil
            wav_path = None
            try:
                if shutil.which("mpv"):
                    subprocess.run(["mpv", "--no-terminal", tmp_name], check=True, stderr=subprocess.DEVNULL, stdout=subprocess.DEVNULL)
                elif shutil.which("ffplay"):
                    subprocess.run(["ffplay", "-nodisp", "-autoexit", "-loglevel", "quiet", tmp_name], check=True, stderr=subprocess.DEVNULL, stdout=subprocess.DEVNULL)
                elif shutil.which("paplay"):
                    if ext == "wav":
                        subprocess.run(["paplay", tmp_name], check=True)
                    else:
                        from pydub import AudioSegment
                        audio = AudioSegment.from_file(tmp_name, format=ext)
                        wav_path = f"{os.path.splitext(tmp_name)[0]}.wav"
                        audio.export(wav_path, format="wav")
                        subprocess.run(["paplay", wav_path], check=True)
                else:
                    print("No suitable audio player found (mpv, ffplay, paplay).")
            except Exception as e:
                print(f"Playback failed: {e}")
            finally:
                if os.path.exists(tmp_name):
                    os.remove(tmp_name)
                if wav_path and os.path.exists(wav_path):
                    os.remove(wav_path)

        await asyncio.to_thread(play_audio)
        return {"status": "ok"}
    except Exception as e:
        return {"status": "error", "detail": str(e)}
    finally:
        voice_agent.set_speaking(False)

@router.post("/stt")
async def stt(audio: UploadFile = File(...)):
    text = await transcribe_audio(audio)
    return {"transcript": text}

@router.post("/stt/record_local")
async def stt_record_local():
    from backend.core.voice_agent import voice_agent
    voice_agent.set_speaking(True) # suspend background listening temporarily
    try:
        text = await transcribe_local_audio()
        return {"transcript": text}
    finally:
        voice_agent.set_speaking(False) # resume background listening

class TTSStatusRequest(BaseModel):
    speaking: bool

@router.post("/tts/status")
async def set_tts_status(req: TTSStatusRequest):
    from backend.core.voice_agent import voice_agent
    voice_agent.set_speaking(req.speaking)
    return {"status": "ok"}

class FolderActionRequest(BaseModel):
    path: str = ""

@router.post("/system/pick-folder")
async def pick_folder():
    """Opens a native Arch Linux GTK/Qt GUI folder picker dialog."""
    import asyncio, sys, os, shutil
    
    selected_path = ""
    home_dir = os.path.expanduser("~")
    home_dir_slash = home_dir.rstrip("/") + "/"

    # 1. Try zenity if available (GTK file chooser)
    if shutil.which("zenity"):
        try:
            proc = await asyncio.create_subprocess_exec(
                "zenity", "--file-selection", "--directory", "--title=Select Project Folder", f"--filename={home_dir_slash}",
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            stdout, _ = await proc.communicate()
            out_str = stdout.decode(errors="replace").strip()
            if out_str and os.path.exists(out_str):
                selected_path = out_str
        except Exception as e:
            print(f"[PickFolder Zenity Exception]: {e}")

    # 2. Try kdialog if available (KDE directory chooser)
    if not selected_path and shutil.which("kdialog"):
        try:
            proc = await asyncio.create_subprocess_exec(
                "kdialog", "--getexistingdirectory", home_dir,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            stdout, _ = await proc.communicate()
            out_str = stdout.decode(errors="replace").strip()
            if out_str and os.path.exists(out_str):
                selected_path = out_str
        except Exception as e:
            print(f"[PickFolder Kdialog Exception]: {e}")

    # 3. Try PyQt6 QFileDialog with DontUseNativeDialog
    if not selected_path:
        try:
            script = (
                "import os; from PyQt6.QtWidgets import QApplication, QFileDialog; "
                "app = QApplication([]); "
                "res = QFileDialog.getExistingDirectory(None, 'Select Project Folder', os.path.expanduser('~'), QFileDialog.Option.DontUseNativeDialog); "
                "print(res)"
            )
            proc = await asyncio.create_subprocess_exec(
                sys.executable, "-c", script,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            stdout, _ = await proc.communicate()
            out_str = stdout.decode(errors="replace").strip()
            if out_str and os.path.exists(out_str):
                selected_path = out_str
        except Exception as e:
            print(f"[PickFolder PyQt6 Exception]: {e}")

    # 4. Try tkinter fallback
    if not selected_path:
        try:
            script_tk = "import tkinter as tk, tkinter.filedialog as fd; root = tk.Tk(); root.withdraw(); root.attributes('-topmost', True); print(fd.askdirectory(title='Select Project Folder'))"
            proc = await asyncio.create_subprocess_exec(
                sys.executable, "-c", script_tk,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            stdout, _ = await proc.communicate()
            out_str = stdout.decode().strip()
            if out_str and os.path.exists(out_str):
                selected_path = out_str
        except Exception as e2:
            print(f"[PickFolder Tkinter Exception]: {e2}")

    if selected_path:
        return {"status": "success", "path": selected_path}
    
    return {"status": "cancelled", "path": ""}

@router.post("/system/open-file-manager")
async def open_file_manager(req: FolderActionRequest):
    """Detects and opens the system file manager across all Linux DEs and WMs."""
    target_path = req.path.strip() or os.path.expanduser("~")
    import shutil, subprocess
    
    fm_candidates = [
        "dolphin",             # KDE Plasma
        "thunar",              # XFCE
        "nautilus",            # GNOME Files
        "pcmanfm-qt",          # LXQt
        "pcmanfm",             # LXDE
        "nemo",                # Cinnamon
        "caja",                # MATE
        "io.elementary.files", # Pantheon
        "yazi",                # Terminal file manager
        "ranger",
        "xdg-open"             # Standard fallback
    ]
    
    fm_bin = next((cmd for cmd in fm_candidates if shutil.which(cmd)), "xdg-open")
    try:
        if fm_bin in ["yazi", "ranger"]:
            terminal_bin = next((t for t in ["kitty", "alacritty", "foot", "wezterm", "gnome-terminal", "konsole"] if shutil.which(t)), None)
            if terminal_bin:
                subprocess.Popen([terminal_bin, "-e", fm_bin, target_path], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                return {"status": "success", "message": f"Opened {target_path} in {fm_bin} ({terminal_bin})"}
        
        subprocess.Popen([fm_bin, target_path], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return {"status": "success", "message": f"Opened {target_path} in {fm_bin}"}
    except Exception as e:
        return {"status": "error", "message": str(e)}

@router.api_route("/system/media", methods=["GET", "HEAD"])
async def get_system_media(path: str, request: Request):
    """Serves local image and video files with HTTP 206 Range streaming support for HTML5 video/audio."""
    if not path or not os.path.exists(path):
        return JSONResponse({"status": "error", "message": "File not found"}, status_code=404)
    if not os.path.isfile(path):
        return JSONResponse({"status": "error", "message": "Path is not a file"}, status_code=400)

    import mimetypes
    mime_type, _ = mimetypes.guess_type(path)
    if not mime_type:
        mime_type = "application/octet-stream"

    file_size = os.path.getsize(path)

    if request.method == "HEAD":
        headers = {
            "Accept-Ranges": "bytes",
            "Content-Length": str(file_size),
            "Content-Type": mime_type,
        }
        return Response(status_code=200, headers=headers, media_type=mime_type)

    range_header = request.headers.get("range")

    if range_header and mime_type.startswith(("video/", "audio/")) and file_size > 0:
        try:
            _, byte_range = range_header.split("=", 1)
            byte_range = byte_range.split(",", 1)[0].strip()
            start_str, end_str = byte_range.split("-", 1)
            if not start_str and end_str:
                suffix_len = int(end_str)
                start = max(0, file_size - suffix_len)
                end = file_size - 1
            else:
                start = int(start_str) if start_str else 0
                end = int(end_str) if end_str else file_size - 1
            if start < 0 or start >= file_size or end < start:
                return Response(
                    status_code=416,
                    headers={"Content-Range": f"bytes */{file_size}"},
                )
            end = min(end, file_size - 1)
            length = end - start + 1

            def chunk_generator():
                with open(path, "rb") as f:
                    f.seek(start)
                    bytes_remaining = length
                    while bytes_remaining > 0:
                        chunk_size = min(128 * 1024, bytes_remaining)
                        data = f.read(chunk_size)
                        if not data:
                            break
                        bytes_remaining -= len(data)
                        yield data

            headers = {
                "Content-Range": f"bytes {start}-{end}/{file_size}",
                "Accept-Ranges": "bytes",
                "Content-Length": str(length),
                "Content-Type": mime_type,
            }
            return StreamingResponse(chunk_generator(), status_code=206, headers=headers)
        except Exception as e:
            print(f"[MediaRangeStreaming Exception]: {e}")

    return FileResponse(path, media_type=mime_type)

class OpenMediaRequest(BaseModel):
    path: str = ""

@router.post("/system/open-external-media")
async def open_external_media(req: OpenMediaRequest):
    """Opens video or image in external Arch Linux player (mpv, vlc, celluloid, xdg-open)."""
    target_path = req.path.strip()
    if not target_path or not os.path.exists(target_path):
        return {"status": "error", "message": "Media file does not exist"}
        
    import shutil, subprocess
    player_bin = next((cmd for cmd in ["mpv", "vlc", "celluloid", "dragon", "xdg-open"] if shutil.which(cmd)), "xdg-open")
    try:
        subprocess.Popen([player_bin, target_path], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return {"status": "success", "message": f"Opened in {player_bin}"}
    except Exception as e:
        return {"status": "error", "message": str(e)}


@router.post("/system/open-in-editor")
async def open_in_editor(req: FolderActionRequest):
    """Opens a local folder or file in VS Code (or fallback editor) safely via argv without a shell."""
    target_path = os.path.expanduser(req.path.strip())
    if not target_path or not os.path.exists(target_path):
        return {"status": "error", "message": "Path does not exist"}
    import shutil, subprocess
    editor_bin = next((cmd for cmd in ["code", "codium", "cursor", "xdg-open"] if shutil.which(cmd)), None)
    if not editor_bin:
        return {"status": "error", "message": "No supported editor (code/codium/cursor/xdg-open) found."}
    try:
        subprocess.Popen([editor_bin, target_path], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
        return {"status": "success", "message": f"Opened {target_path} in {editor_bin}"}
    except Exception as e:
        return {"status": "error", "message": str(e)}
