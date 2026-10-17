import os
import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv

from backend.api.routes import router
from backend.api.ws import router as ws_router
from backend.api.mobile_portal import router as mobile_router, get_local_ip
from backend.core.context_engine import context_engine

load_dotenv()

app = FastAPI(title="LUNA OS X - AI Core")

from backend.core.voice_agent import voice_agent

@app.on_event("startup")
async def startup_event():
    context_engine.start()
    # Try to start voice agent natively for mic fallback
    try:
        voice_agent.start_background_listening()
    except Exception as e:
        print(f"Failed to start native mic: {e}")
    
    # Start WhatsApp Agent
    try:
        from backend.agents.whatsapp_agent import whatsapp_manager
        whatsapp_manager.start()
        print("WhatsApp agent successfully started.")
    except Exception as e:
        print(f"Failed to start WhatsApp agent: {e}")

    # Mobile Port Announcement
    try:
        import qrcode
        ip = get_local_ip()
        mobile_url = f"http://{ip}:3000/mobile"
        print("\n" + "="*50)
        print(f"📱 LUNA MOBILE PORT READY: {mobile_url}")
        print("Scan with phone on same Wi-Fi/Hotspot:")
        qr = qrcode.QRCode()
        qr.add_data(mobile_url)
        qr.print_ascii(invert=True)
        print("="*50 + "\n")
    except Exception as e:
        print(f"Mobile banner notice: {e}")

@app.on_event("shutdown")
async def shutdown_event():
    context_engine.stop()
    try:
        from backend.agents.whatsapp_agent import whatsapp_manager
        whatsapp_manager.stop()
    except Exception:
        pass

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router, prefix="/api")
app.include_router(mobile_router)
app.include_router(mobile_router, prefix="/api")
app.include_router(ws_router)

from fastapi.staticfiles import StaticFiles
if os.path.exists("public/assets"):
    app.mount("/assets", StaticFiles(directory="public/assets"), name="assets")

if __name__ == "__main__":
    uvicorn.run("backend.main:app", host="0.0.0.0", port=3000, reload=True)

