import os
import socket
import psutil
import datetime
from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse, JSONResponse, FileResponse

router = APIRouter()

import io
import base64
import qrcode

@router.get("/download/luna.apk")
async def download_apk():
    root_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    candidate_paths = [
        os.path.join(root_dir, "public", "LunaController.apk"),
        os.path.join(root_dir, "dist", "LunaController.apk"),
        os.path.join(root_dir, "mobile_app", "LunaController.apk"),
        "/opt/luna-ai/public/LunaController.apk",
        os.path.expanduser("~/.local/share/luna-ai/public/LunaController.apk"),
    ]
    for apk_path in candidate_paths:
        if os.path.exists(apk_path):
            return FileResponse(
                apk_path,
                media_type="application/vnd.android.package-archive",
                filename="LunaController.apk"
            )
    return JSONResponse(status_code=404, content={"error": "LunaController.apk not found on server."})

def get_local_ip() -> str:
    """Detects the host's primary local LAN IP address."""
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(('1.1.1.1', 80))
        ip = s.getsockname()[0]
    except Exception:
        try:
            ip = socket.gethostbyname(socket.gethostname())
        except Exception:
            ip = "127.0.0.1"
    finally:
        s.close()
    return ip

def generate_qr_data_url(data: str) -> str:
    """Generates a high-tech cyan/dark base64 PNG (or SVG fallback) data URL."""
    # Attempt PNG first via PIL
    try:
        qr = qrcode.QRCode(
            version=1,
            error_correction=qrcode.constants.ERROR_CORRECT_M,
            box_size=8,
            border=2
        )
        qr.add_data(data)
        qr.make(fit=True)
        img = qr.make_image(fill_color="#00f0ff", back_color="#000814")
        buf = io.BytesIO()
        img.save(buf, format="PNG")
        data_b64 = base64.b64encode(buf.getvalue()).decode("utf-8")
        return f"data:image/png;base64,{data_b64}"
    except Exception as e:
        # Fallback to zero-dependency SVG vector QR
        try:
            import qrcode.image.svg
            factory = qrcode.image.svg.SvgPathImage
            svg_qr = qrcode.QRCode(
                version=1,
                error_correction=qrcode.constants.ERROR_CORRECT_M,
                box_size=8,
                border=2,
                image_factory=factory
            )
            svg_qr.add_data(data)
            svg_qr.make(fit=True)
            svg_img = svg_qr.make_image()
            buf = io.BytesIO()
            svg_img.save(buf)
            data_b64 = base64.b64encode(buf.getvalue()).decode("utf-8")
            return f"data:image/svg+xml;base64,{data_b64}"
        except Exception as svg_err:
            print(f"Error generating QR data URL: {e} | SVG fallback: {svg_err}")
            return ""

@router.get("/network/info")
async def network_info(request: Request):
    """Returns local network addresses and QR code for mobile connection."""
    host_ip = get_local_ip()
    backend_port = 3000
    vite_port = 5173
    
    mobile_url = f"http://{host_ip}:{backend_port}/mobile"
    vite_url = f"http://{host_ip}:{vite_port}"
    apk_url = f"http://{host_ip}:{backend_port}/download/luna.apk"
    qr_data_url = generate_qr_data_url(mobile_url)
    
    return {
        "status": "online",
        "host_ip": host_ip,
        "backend_port": backend_port,
        "vite_port": vite_port,
        "mobile_url": mobile_url,
        "vite_url": vite_url,
        "apk_url": apk_url,
        "qr_data_url": qr_data_url,
        "timestamp": datetime.datetime.now().isoformat()
    }

@router.get("/network/qr")
async def network_qr(request: Request):
    """Dedicated endpoint returning QR code data URL for mobile port."""
    host_ip = get_local_ip()
    mobile_url = f"http://{host_ip}:3000/mobile"
    return {
        "mobile_url": mobile_url,
        "qr_data_url": generate_qr_data_url(mobile_url),
        "host_ip": host_ip
    }

@router.get("/mobile", response_class=HTMLResponse)
async def mobile_portal_view(request: Request):
    """Serves the Luna AI High-Tech Cyber Blue Mobile Application."""
    host_ip = get_local_ip()
    
    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no">
  <meta name="theme-color" content="#000814">
  <meta name="apple-mobile-web-app-capable" content="yes">
  <meta name="apple-mobile-web-app-status-bar-style" content="black-translucent">
  <title>LUNA OS X - Cyber Arc Deck</title>
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=JetBrains+Mono:ital,wght@0,300;0,400;0,600;0,700;1,400&family=Orbitron:wght@400;600;700;900&family=Rajdhani:wght@500;600;700&display=swap" rel="stylesheet">
  <style>
    :root {{
      --bg-dark: #000814;
      --bg-surface: rgba(2, 12, 32, 0.85);
      --border-cyan: rgba(0, 240, 255, 0.35);
      --cyan: #00f0ff;
      --cyan-bright: #70ffff;
      --cyan-glow: 0 0 20px rgba(0, 240, 255, 0.6);
      --blue-core: #0055ff;
      --neon-emerald: #00ff9d;
      --neon-amber: #ffaa00;
      --danger-red: #ff3366;
      --text-main: #e0f2fe;
      --text-muted: #64748b;
    }}
    * {{
      box-sizing: border-box;
      margin: 0;
      padding: 0;
      -webkit-tap-highlight-color: transparent;
      user-select: none;
    }}
    body {{
      background-color: var(--bg-dark);
      background-image: 
        radial-gradient(circle at 50% 15%, rgba(0, 119, 255, 0.25) 0%, transparent 60%),
        radial-gradient(circle at 100% 100%, rgba(0, 240, 255, 0.15) 0%, transparent 50%),
        url('/assets/cyber_bg.jpg');
      background-size: cover;
      background-position: center;
      background-attachment: fixed;
      color: var(--text-main);
      font-family: 'Rajdhani', -apple-system, BlinkMacSystemFont, sans-serif;
      min-height: 100vh;
      overflow-x: hidden;
      padding-bottom: 80px;
    }}

    /* Cyber Scanline Overlay */
    body::before {{
      content: "";
      position: fixed;
      top: 0; left: 0; right: 0; bottom: 0;
      background: linear-gradient(rgba(18, 16, 16, 0) 50%, rgba(0, 0, 0, 0.25) 50%);
      background-size: 100% 4px;
      z-index: 999;
      pointer-events: none;
      opacity: 0.4;
    }}

    /* BOOT SEQUENCE OVERLAY */
    #bootScreen {{
      position: fixed;
      inset: 0;
      background: #00040a;
      z-index: 10000;
      display: flex;
      flex-direction: column;
      justify-content: center;
      align-items: center;
      padding: 24px;
      transition: opacity 0.6s ease, visibility 0.6s;
    }}
    .boot-reactor-ring {{
      width: 140px;
      height: 140px;
      border: 3px solid rgba(0, 240, 255, 0.2);
      border-top: 3px solid var(--cyan);
      border-bottom: 3px solid var(--blue-core);
      border-radius: 50%;
      animation: bootSpin 1.5s linear infinite;
      display: flex;
      justify-content: center;
      align-items: center;
      box-shadow: 0 0 35px rgba(0, 240, 255, 0.4);
    }}
    .boot-reactor-inner {{
      width: 90px;
      height: 90px;
      border: 2px dashed var(--cyan);
      border-radius: 50%;
      animation: bootSpinRev 2s linear infinite;
      background: radial-gradient(circle, rgba(0, 240, 255, 0.4) 0%, transparent 70%);
    }}
    @keyframes bootSpin {{
      from {{ transform: rotate(0deg); }}
      to {{ transform: rotate(360deg); }}
    }}
    @keyframes bootSpinRev {{
      from {{ transform: rotate(360deg); }}
      to {{ transform: rotate(0deg); }}
    }}
    .boot-title {{
      font-family: 'Orbitron', monospace;
      font-size: 20px;
      font-weight: 900;
      letter-spacing: 4px;
      margin-top: 24px;
      background: linear-gradient(90deg, #fff, var(--cyan), #0077ff);
      -webkit-background-clip: text;
      -webkit-text-fill-color: transparent;
    }}
    .boot-terminal {{
      font-family: 'JetBrains Mono', monospace;
      font-size: 11px;
      color: var(--cyan);
      margin-top: 16px;
      line-height: 1.6;
      text-align: left;
      width: 100%;
      max-width: 320px;
      height: 70px;
      overflow: hidden;
      opacity: 0.85;
    }}
    .boot-progress-wrap {{
      width: 100%;
      max-width: 280px;
      height: 4px;
      background: rgba(255, 255, 255, 0.1);
      border-radius: 2px;
      margin-top: 16px;
      overflow: hidden;
    }}
    .boot-progress-bar {{
      height: 100%;
      width: 0%;
      background: linear-gradient(90deg, var(--blue-core), var(--cyan), var(--neon-emerald));
      transition: width 0.1s linear;
      box-shadow: 0 0 10px var(--cyan);
    }}
    .boot-skip {{
      position: absolute;
      bottom: 30px;
      font-family: 'JetBrains Mono', monospace;
      font-size: 10px;
      color: var(--text-muted);
      letter-spacing: 2px;
      border: 1px solid rgba(255, 255, 255, 0.15);
      padding: 6px 14px;
      border-radius: 20px;
      cursor: pointer;
    }}

    /* TOP HEADER */
    header {{
      display: flex;
      justify-content: space-between;
      align-items: center;
      padding: 12px 16px;
      background: rgba(0, 8, 20, 0.88);
      backdrop-filter: blur(16px);
      border-bottom: 1px solid var(--border-cyan);
      position: sticky;
      top: 0;
      z-index: 100;
    }}
    .header-logo {{
      display: flex;
      align-items: center;
      gap: 10px;
    }}
    .logo-badge {{
      width: 28px;
      height: 28px;
      border-radius: 6px;
      border: 1px solid var(--cyan);
      box-shadow: 0 0 10px rgba(0, 240, 255, 0.5);
      background-image: url('/assets/luna_icon.jpg');
      background-size: cover;
    }}
    .header-title {{
      font-family: 'Orbitron', sans-serif;
      font-weight: 800;
      font-size: 15px;
      letter-spacing: 2px;
      color: #fff;
      display: flex;
      flex-direction: column;
    }}
    .header-sub {{
      font-family: 'JetBrains Mono', monospace;
      font-size: 9px;
      color: var(--cyan);
      letter-spacing: 1px;
    }}
    .host-pill {{
      font-family: 'JetBrains Mono', monospace;
      font-size: 11px;
      padding: 4px 10px;
      border-radius: 12px;
      background: rgba(0, 240, 255, 0.1);
      border: 1px solid var(--border-cyan);
      color: var(--cyan);
      display: flex;
      align-items: center;
      gap: 6px;
    }}
    .ping-dot {{
      width: 6px;
      height: 6px;
      border-radius: 50%;
      background: var(--neon-emerald);
      box-shadow: 0 0 8px var(--neon-emerald);
    }}

    /* MAIN CONTAINER */
    main {{
      padding: 14px;
      max-width: 520px;
      margin: 0 auto;
      display: flex;
      flex-direction: column;
      gap: 14px;
    }}

    /* TAB CONTENTS */
    .tab-page {{
      display: none;
      flex-direction: column;
      gap: 14px;
      animation: fadeIn 0.25s ease;
    }}
    .tab-page.active {{
      display: flex;
    }}
    @keyframes fadeIn {{
      from {{ opacity: 0; transform: translateY(6px); }}
      to {{ opacity: 1; transform: translateY(0); }}
    }}

    /* CARDS */
    .cyber-card {{
      background: var(--bg-surface);
      backdrop-filter: blur(20px);
      border: 1px solid var(--border-cyan);
      border-radius: 16px;
      padding: 16px;
      box-shadow: 0 8px 32px rgba(0, 0, 0, 0.6), inset 0 0 15px rgba(0, 240, 255, 0.05);
      position: relative;
      overflow: hidden;
    }}
    .cyber-card::after {{
      content: "";
      position: absolute;
      top: 0; left: 0;
      width: 24px; height: 2px;
      background: var(--cyan);
      box-shadow: 0 0 10px var(--cyan);
    }}
    .card-title-bar {{
      display: flex;
      justify-content: space-between;
      align-items: center;
      margin-bottom: 12px;
      font-family: 'Orbitron', monospace;
      font-size: 11px;
      font-weight: 700;
      color: var(--cyan);
      letter-spacing: 1.5px;
      text-transform: uppercase;
    }}

    /* ARC REACTOR SECTION */
    .reactor-container {{
      display: flex;
      flex-direction: column;
      align-items: center;
      padding: 10px 0;
      position: relative;
    }}
    .arc-reactor-wrapper {{
      position: relative;
      width: 210px;
      height: 210px;
      display: flex;
      justify-content: center;
      align-items: center;
      cursor: pointer;
    }}
    /* Outer Rotating Stator Ring */
    .reactor-stator {{
      position: absolute;
      inset: 0;
      border: 2px dashed rgba(0, 240, 255, 0.4);
      border-radius: 50%;
      animation: statorSpin 16s linear infinite;
    }}
    .reactor-stator::before {{
      content: "";
      position: absolute;
      inset: -6px;
      border: 1px solid rgba(0, 119, 255, 0.4);
      border-radius: 50%;
    }}
    @keyframes statorSpin {{
      from {{ transform: rotate(0deg); }}
      to {{ transform: rotate(360deg); }}
    }}
    /* Middle Energy Ring */
    .reactor-energy-ring {{
      position: absolute;
      width: 175px;
      height: 175px;
      border: 3px solid transparent;
      border-top: 3px solid var(--cyan);
      border-bottom: 3px solid var(--blue-core);
      border-radius: 50%;
      animation: energySpin 4s cubic-bezier(0.4, 0, 0.2, 1) infinite;
      box-shadow: 0 0 25px rgba(0, 240, 255, 0.35);
    }}
    @keyframes energySpin {{
      0% {{ transform: rotate(0deg) scale(0.98); }}
      50% {{ transform: rotate(180deg) scale(1.02); }}
      100% {{ transform: rotate(360deg) scale(0.98); }}
    }}
    /* Central Core */
    .reactor-core-img {{
      width: 140px;
      height: 140px;
      border-radius: 50%;
      background-image: url('/assets/arc_reactor.jpg');
      background-size: cover;
      background-position: center;
      border: 2px solid var(--cyan);
      box-shadow: 0 0 35px rgba(0, 240, 255, 0.8), inset 0 0 20px rgba(0, 240, 255, 0.6);
      transition: all 0.3s cubic-bezier(0.175, 0.885, 0.32, 1.275);
      display: flex;
      justify-content: center;
      align-items: center;
    }}
    .arc-reactor-wrapper:active .reactor-core-img {{
      transform: scale(0.93);
      box-shadow: 0 0 50px var(--cyan);
    }}
    /* Reactor States */
    .reactor-listening .reactor-energy-ring {{
      border-color: var(--neon-amber) var(--cyan);
      animation-duration: 0.8s;
      box-shadow: 0 0 40px var(--neon-amber);
    }}
    .reactor-listening .reactor-core-img {{
      border-color: var(--neon-amber);
      box-shadow: 0 0 50px var(--neon-amber);
      filter: saturate(1.8) hue-rotate(-20deg);
    }}
    .reactor-thinking .reactor-energy-ring {{
      border-color: var(--blue-core) var(--neon-emerald);
      animation-duration: 0.4s;
    }}
    .reactor-speaking .reactor-core-img {{
      animation: speakingPulse 0.4s infinite alternate;
    }}
    @keyframes speakingPulse {{
      from {{ transform: scale(1); box-shadow: 0 0 30px var(--cyan); }}
      to {{ transform: scale(1.06); box-shadow: 0 0 60px var(--cyan-bright); }}
    }}

    .reactor-status-tag {{
      margin-top: 14px;
      font-family: 'Orbitron', monospace;
      font-size: 11px;
      font-weight: 700;
      letter-spacing: 2px;
      color: var(--cyan);
      text-transform: uppercase;
      text-align: center;
      background: rgba(0, 240, 255, 0.08);
      border: 1px solid var(--border-cyan);
      padding: 4px 14px;
      border-radius: 20px;
    }}

    /* SPEECH CONSOLE */
    .speech-console {{
      background: rgba(0, 4, 12, 0.8);
      border: 1px solid var(--border-cyan);
      border-radius: 12px;
      padding: 12px;
      font-family: 'JetBrains Mono', monospace;
      font-size: 12px;
      line-height: 1.5;
      min-height: 80px;
      max-height: 130px;
      overflow-y: auto;
      color: #7dd3fc;
      white-space: pre-wrap;
    }}
    .speech-label {{
      color: var(--cyan);
      font-weight: 700;
      margin-right: 6px;
    }}

    /* INPUT ROW */
    .input-row {{
      display: flex;
      gap: 8px;
      align-items: center;
    }}
    .cyber-input {{
      flex: 1;
      background: rgba(0, 8, 24, 0.7);
      border: 1px solid var(--border-cyan);
      border-radius: 12px;
      padding: 12px 14px;
      font-family: 'Rajdhani', sans-serif;
      font-size: 15px;
      font-weight: 600;
      color: #fff;
      outline: none;
      user-select: text;
    }}
    .cyber-input:focus {{
      border-color: var(--cyan);
      box-shadow: 0 0 15px rgba(0, 240, 255, 0.4);
    }}
    .cyber-btn-icon {{
      width: 46px;
      height: 46px;
      border-radius: 12px;
      background: rgba(0, 240, 255, 0.15);
      border: 1px solid var(--cyan);
      color: var(--cyan);
      display: flex;
      justify-content: center;
      align-items: center;
      cursor: pointer;
      transition: all 0.15s;
    }}
    .cyber-btn-icon:active {{
      transform: scale(0.92);
      background: var(--cyan);
      color: #000;
    }}

    /* QUICK ACTION CHIPS */
    .chip-scroll {{
      display: flex;
      gap: 8px;
      overflow-x: auto;
      padding-bottom: 4px;
      scrollbar-width: none;
    }}
    .chip-scroll::-webkit-scrollbar {{ display: none; }}
    .cyber-chip {{
      background: rgba(0, 240, 255, 0.08);
      border: 1px solid rgba(0, 240, 255, 0.25);
      padding: 7px 12px;
      border-radius: 20px;
      font-family: 'Rajdhani', sans-serif;
      font-size: 13px;
      font-weight: 600;
      color: var(--text-main);
      white-space: nowrap;
      cursor: pointer;
      display: flex;
      align-items: center;
      gap: 6px;
    }}
    .cyber-chip:active {{
      background: var(--cyan);
      color: #000;
    }}

    /* VITALS MINI-BAR */
    .vitals-bar {{
      display: grid;
      grid-template-columns: repeat(3, 1fr);
      gap: 8px;
    }}
    .vital-cell {{
      background: rgba(0, 0, 0, 0.4);
      border: 1px solid rgba(255, 255, 255, 0.07);
      border-radius: 10px;
      padding: 8px;
      text-align: center;
    }}
    .vital-title {{
      font-size: 10px;
      color: var(--text-muted);
      font-family: 'Orbitron', monospace;
      letter-spacing: 1px;
    }}
    .vital-number {{
      font-family: 'JetBrains Mono', monospace;
      font-size: 16px;
      font-weight: 700;
      color: var(--cyan);
      margin-top: 2px;
    }}

    /* CONTROLS MATRIX */
    .grid-2x4 {{
      display: grid;
      grid-template-columns: repeat(2, 1fr);
      gap: 10px;
    }}
    .grid-4x {{
      display: grid;
      grid-template-columns: repeat(4, 1fr);
      gap: 8px;
    }}
    .control-btn {{
      background: rgba(0, 240, 255, 0.06);
      border: 1px solid rgba(0, 240, 255, 0.2);
      border-radius: 12px;
      padding: 14px 10px;
      display: flex;
      flex-direction: column;
      align-items: center;
      justify-content: center;
      gap: 8px;
      color: #fff;
      cursor: pointer;
      transition: all 0.15s;
    }}
    .control-btn:active {{
      transform: scale(0.94);
      border-color: var(--cyan);
      background: rgba(0, 240, 255, 0.25);
    }}
    .control-btn svg {{
      width: 22px;
      height: 22px;
      stroke: var(--cyan);
    }}
    .control-btn span {{
      font-size: 12px;
      font-weight: 600;
      letter-spacing: 0.5px;
    }}
    .btn-danger-cyber {{
      border-color: rgba(255, 51, 102, 0.3);
    }}
    .btn-danger-cyber svg {{
      stroke: var(--danger-red);
    }}

    /* TERMINAL */
    .term-window {{
      background: #00040a;
      border: 1px solid var(--border-cyan);
      border-radius: 12px;
      padding: 12px;
      font-family: 'JetBrains Mono', monospace;
      font-size: 11px;
      color: #34d399;
      height: 220px;
      overflow-y: auto;
      white-space: pre-wrap;
      user-select: text;
    }}

    /* SETTINGS FORM */
    .setting-group {{
      display: flex;
      flex-direction: column;
      gap: 6px;
      margin-bottom: 12px;
    }}
    .setting-label {{
      font-family: 'Orbitron', monospace;
      font-size: 11px;
      color: var(--cyan);
      letter-spacing: 1px;
      display: flex;
      justify-content: space-between;
    }}
    .setting-input {{
      background: rgba(0, 0, 0, 0.5);
      border: 1px solid var(--border-cyan);
      border-radius: 8px;
      padding: 10px 12px;
      color: #fff;
      font-family: 'JetBrains Mono', monospace;
      font-size: 12px;
      outline: none;
      user-select: text;
    }}
    .setting-select {{
      background: #020c20;
      border: 1px solid var(--border-cyan);
      border-radius: 8px;
      padding: 10px 12px;
      color: #fff;
      font-family: 'JetBrains Mono', monospace;
      font-size: 12px;
      outline: none;
    }}
    .toggle-row {{
      display: flex;
      justify-content: space-between;
      align-items: center;
      padding: 10px 0;
      border-bottom: 1px solid rgba(255, 255, 255, 0.06);
    }}
    .cyber-switch {{
      position: relative;
      display: inline-block;
      width: 44px;
      height: 24px;
    }}
    .cyber-switch input {{ opacity: 0; width: 0; height: 0; }}
    .slider {{
      position: absolute;
      cursor: pointer;
      inset: 0;
      background-color: rgba(255, 255, 255, 0.15);
      transition: .3s;
      border-radius: 24px;
      border: 1px solid var(--border-cyan);
    }}
    .slider:before {{
      position: absolute;
      content: "";
      height: 16px;
      width: 16px;
      left: 3px;
      bottom: 3px;
      background-color: white;
      transition: .3s;
      border-radius: 50%;
    }}
    input:checked + .slider {{
      background-color: var(--cyan);
      box-shadow: 0 0 10px var(--cyan);
    }}
    input:checked + .slider:before {{
      transform: translateX(20px);
      background-color: #000;
    }}

    /* BOTTOM NAV BAR */
    nav.bottom-deck {{
      position: fixed;
      bottom: 0;
      left: 0; right: 0;
      height: 64px;
      background: rgba(0, 8, 20, 0.95);
      backdrop-filter: blur(20px);
      border-top: 1px solid var(--border-cyan);
      display: flex;
      justify-content: space-around;
      align-items: center;
      z-index: 500;
    }}
    .nav-btn {{
      background: none;
      border: none;
      display: flex;
      flex-direction: column;
      align-items: center;
      gap: 4px;
      color: var(--text-muted);
      cursor: pointer;
      transition: all 0.2s;
    }}
    .nav-btn svg {{
      width: 20px;
      height: 20px;
      stroke: var(--text-muted);
      transition: all 0.2s;
    }}
    .nav-btn span {{
      font-family: 'Orbitron', monospace;
      font-size: 9px;
      letter-spacing: 1px;
    }}
    .nav-btn.active {{
      color: var(--cyan);
    }}
    .nav-btn.active svg {{
      stroke: var(--cyan);
      filter: drop-shadow(0 0 8px var(--cyan));
      transform: translateY(-2px);
    }}
  </style>
</head>
<body>

  <!-- BOOT ANIMATION SCREEN -->
  <div id="bootScreen">
    <div class="boot-reactor-ring">
      <div class="boot-reactor-inner"></div>
    </div>
    <div class="boot-title">LUNA OS X</div>
    <div class="boot-terminal" id="bootTerminal">
      [00.012] NEURAL KERNEL INITIALIZATION...<br>
      [00.140] CALIBRATING DUAL-PHASE ARC CORE...<br>
      [00.410] ESTABLISHING QUANTUM WORKSTATION LINK...
    </div>
    <div class="boot-progress-wrap">
      <div class="boot-progress-bar" id="bootProgressBar"></div>
    </div>
    <button class="boot-skip" onclick="skipBoot()">BYPASS SEQUENCE</button>
  </div>

  <!-- TOP HEADER -->
  <header>
    <div class="header-logo">
      <div class="logo-badge"></div>
      <div class="header-title">
        <span>LUNA AI</span>
        <span class="header-sub">ARCH LINUX PORT</span>
      </div>
    </div>
    <div class="host-pill" onclick="switchTab('tabSettings')">
      <div class="ping-dot"></div>
      <span id="headerIp">{host_ip}:3000</span>
    </div>
  </header>

  <main>

    <!-- TAB 1: REACTOR CORE (HOME) -->
    <div id="tabHome" class="tab-page active">
      
      <!-- Native APK Download Banner -->
      <div style="display: flex; justify-content: space-between; align-items: center; background: rgba(0, 240, 255, 0.1); border: 1px solid var(--border-cyan); border-radius: 12px; padding: 10px 14px;">
        <div>
          <div style="font-size: 13px; font-weight: 700; color: var(--cyan); font-family: 'Orbitron', monospace;">NATIVE ANDROID APK READY</div>
          <div style="font-size: 11px; color: var(--text-muted);">All hardware & overlay permissions configured</div>
        </div>
        <a href="/download/luna.apk" download style="background: linear-gradient(90deg, #0077ff, var(--cyan)); color: #000814; font-family: 'Orbitron', monospace; font-size: 10px; font-weight: 900; padding: 6px 12px; border-radius: 8px; text-decoration: none; letter-spacing: 1px;">
          INSTALL APK
        </a>
      </div>

      <!-- Center Arc Reactor -->
      <div class="cyber-card reactor-container">
        <div class="card-title-bar" style="width: 100%;">
          <span>ARC REACTOR VOICE ENGINE</span>
          <span style="color: var(--neon-emerald);" id="reactorSubsystem">QUANTUM STABLE</span>
        </div>

        <div class="arc-reactor-wrapper" id="arcReactor" onclick="handleReactorClick()">
          <div class="reactor-stator"></div>
          <div class="reactor-energy-ring"></div>
          <div class="reactor-core-img"></div>
        </div>

        <div class="reactor-status-tag" id="reactorStatusText">
          TAP REACTOR TO COMMAND LUNA
        </div>
      </div>

      <!-- Speech Output Console -->
      <div class="cyber-card">
        <div class="card-title-bar">
          <span>NEURAL SPEECH HUD</span>
          <div style="display: flex; align-items: center; gap: 8px;">
            <button id="btnPlaySpeech" onclick="replayAudio()" style="background: rgba(0, 240, 255, 0.15); border: 1px solid var(--cyan); color: var(--cyan); font-family: 'Orbitron'; font-size: 9px; padding: 3px 8px; border-radius: 4px; display: none; cursor: pointer;">
              ▶ PLAY VOICE
            </button>
            <span id="audioRouteLabel" style="font-size: 9px; color: var(--text-muted);">MOBILE SPEAKER</span>
          </div>
        </div>
        <div class="speech-console" id="speechConsole">
          <span class="speech-label">🌙 Luna:</span>Arc Reactor online. Linked to Arch Linux workstation. Ready for voice activation.
        </div>
      </div>

      <!-- Quick Command Input -->
      <div class="cyber-card">
        <div class="input-row">
          <input type="text" id="commandInput" class="cyber-input" placeholder="Speak or enter prompt..." autocomplete="off">
          <button class="cyber-btn-icon" id="btnMicTrigger" onclick="handleReactorClick()" title="Voice Activation">
            <svg width="22" height="22" fill="none" stroke="currentColor" stroke-width="2" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" d="M19 11a7 7 0 01-7 7m0 0a7 7 0 01-7-7m7 7v4m0 0H8m4 0h4m-4-8a3 3 0 003-3V5a3 3 0 00-6 0v6a3 3 0 003 3z"/></svg>
          </button>
          <button class="cyber-btn-icon" onclick="sendInputText()" title="Transmit">
            <svg width="20" height="20" fill="none" stroke="currentColor" stroke-width="2" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" d="M14 5l7 7m0 0l-7 7m7-7H3"/></svg>
          </button>
        </div>
      </div>

      <!-- Quick Action Chips -->
      <div class="chip-scroll">
        <div class="cyber-chip" onclick="execSystem('loginctl lock-session || hyprlock', 'Locked PC')">🔒 Lock PC</div>
        <div class="cyber-chip" onclick="execSystem('code .', 'Opened VS Code')">🧑‍💻 VS Code</div>
        <div class="cyber-chip" onclick="controlMedia('play-pause')">⏯️ Play/Pause</div>
        <div class="cyber-chip" onclick="execSystem('grim /tmp/luna-shot.png', 'Screenshot Saved')">📸 Screenshot</div>
        <div class="cyber-chip" onclick="execSystem('firefox', 'Opened Firefox')">🦊 Firefox</div>
        <div class="cyber-chip" onclick="execSystem('systemctl suspend', 'Laptop Suspended')">💤 Sleep PC</div>
      </div>

      <!-- Vitals Mini Bar -->
      <div class="vitals-bar">
        <div class="vital-cell">
          <div class="vital-title">CPU LOAD</div>
          <div class="vital-number" id="vitalCpu">--%</div>
        </div>
        <div class="vital-cell">
          <div class="vital-title">RAM USAGE</div>
          <div class="vital-number" id="vitalRam">--%</div>
        </div>
        <div class="vital-cell">
          <div class="vital-title">PHONE BATTERY</div>
          <div class="vital-number" id="vitalBat">100%</div>
        </div>
      </div>

    </div>

    <!-- TAB 2: CONTROLS MATRIX -->
    <div id="tabControls" class="tab-page">
      
      <!-- Workstation Power Matrix -->
      <div class="cyber-card">
        <div class="card-title-bar">
          <span>WORKSTATION POWER & SESSION</span>
        </div>
        <div class="grid-2x4">
          <button class="control-btn" onclick="execSystem('loginctl lock-session || hyprlock', 'Lock Session')">
            <svg fill="none" stroke="currentColor" stroke-width="2" viewBox="0 0 24 24"><rect x="3" y="11" width="18" height="11" rx="2" ry="2"/><path d="M7 11V7a5 5 0 0110 0v4"/></svg>
            <span>Lock Screen</span>
          </button>
          <button class="control-btn btn-danger-cyber" onclick="execSystem('systemctl suspend', 'Sleep Laptop')">
            <svg fill="none" stroke="currentColor" stroke-width="2" viewBox="0 0 24 24"><path d="M18.36 6.64a9 9 0 1 1-12.73 0"/><line x1="12" y1="2" x2="12" y2="12"/></svg>
            <span>Suspend / Sleep</span>
          </button>
          <button class="control-btn" onclick="execSystem('reboot', 'Rebooting PC')">
            <svg fill="none" stroke="currentColor" stroke-width="2" viewBox="0 0 24 24"><path d="M23 4v6h-6M1 20v-6h6"/><path d="M3.51 9a9 9 0 0 1 14.85-3.36L23 10M1 14l4.64 4.36A9 9 0 0 0 20.49 15"/></svg>
            <span>Reboot PC</span>
          </button>
          <button class="control-btn btn-danger-cyber" onclick="execSystem('shutdown now', 'Shutdown PC')">
            <svg fill="none" stroke="currentColor" stroke-width="2" viewBox="0 0 24 24"><circle cx="12" cy="12" r="10"/><path d="M12 2v10"/></svg>
            <span>Shutdown PC</span>
          </button>
        </div>
      </div>

      <!-- App Launch Matrix -->
      <div class="cyber-card">
        <div class="card-title-bar">
          <span>WORKSTATION APP LAUNCHER</span>
        </div>
        <div class="grid-4x">
          <button class="control-btn" onclick="execSystem('code .', 'VS Code')">
            <svg fill="none" stroke="currentColor" stroke-width="2" viewBox="0 0 24 24"><polyline points="16 18 22 12 16 6"/><polyline points="8 6 2 12 8 18"/></svg>
            <span>VS Code</span>
          </button>
          <button class="control-btn" onclick="execSystem('firefox', 'Firefox')">
            <svg fill="none" stroke="currentColor" stroke-width="2" viewBox="0 0 24 24"><circle cx="12" cy="12" r="10"/><path d="M12 2a14.5 14.5 0 0 0 0 20 14.5 14.5 0 0 0 0-20"/><path d="M2 12h20"/></svg>
            <span>Firefox</span>
          </button>
          <button class="control-btn" onclick="execSystem('kitty || alacritty', 'Terminal')">
            <svg fill="none" stroke="currentColor" stroke-width="2" viewBox="0 0 24 24"><polyline points="4 17 10 11 4 5"/><line x1="12" y1="19" x2="20" y2="19"/></svg>
            <span>Kitty</span>
          </button>
          <button class="control-btn" onclick="execSystem('xdg-open https://web.whatsapp.com', 'WhatsApp')">
            <svg fill="none" stroke="currentColor" stroke-width="2" viewBox="0 0 24 24"><path d="M21 11.5a8.38 8.38 0 0 1-.9 3.8 8.5 8.5 0 0 1-7.6 4.7 8.38 8.38 0 0 1-3.8-.9L3 21l1.9-5.7a8.38 8.38 0 0 1-.9-3.8 8.5 8.5 0 0 1 4.7-7.6 8.38 8.38 0 0 1 3.8-.9h.5a8.48 8.48 0 0 1 8 8v.5z"/></svg>
            <span>WhatsApp</span>
          </button>
        </div>
      </div>

      <!-- Media & Audio Deck -->
      <div class="cyber-card">
        <div class="card-title-bar">
          <span>MEDIA CONTROL DECK</span>
        </div>
        <div style="display: flex; flex-direction: column; gap: 12px;">
          <div class="grid-4x">
            <button class="control-btn" onclick="controlMedia('previous')">
              <svg fill="none" stroke="currentColor" stroke-width="2" viewBox="0 0 24 24"><polygon points="19 20 9 12 19 4 19 20"/><line x1="5" y1="19" x2="5" y2="5"/></svg>
              <span>Previous</span>
            </button>
            <button class="control-btn" onclick="controlMedia('play-pause')">
              <svg fill="none" stroke="currentColor" stroke-width="2" viewBox="0 0 24 24"><circle cx="12" cy="12" r="10"/><polygon points="10 8 16 12 10 16 10 8"/></svg>
              <span>Play/Pause</span>
            </button>
            <button class="control-btn" onclick="controlMedia('next')">
              <svg fill="none" stroke="currentColor" stroke-width="2" viewBox="0 0 24 24"><polygon points="5 4 15 12 5 20 5 4"/><line x1="19" y1="5" x2="19" y2="19"/></svg>
              <span>Next</span>
            </button>
            <button class="control-btn" onclick="execSystem('wpctl set-mute @DEFAULT_AUDIO_SINK@ toggle', 'Mute Toggle')">
              <svg fill="none" stroke="currentColor" stroke-width="2" viewBox="0 0 24 24"><polygon points="11 5 6 9 2 9 2 15 6 15 11 19 11 5"/><line x1="23" y1="9" x2="17" y2="15"/><line x1="17" y1="9" x2="23" y2="15"/></svg>
              <span>Mute</span>
            </button>
          </div>
          <div style="display: flex; align-items: center; gap: 10px;">
            <span style="font-size: 11px; font-family: 'Orbitron'; color: var(--cyan);">VOL</span>
            <input type="range" id="volSlider" min="0" max="100" value="65" style="flex: 1; accent-color: var(--cyan);" onchange="setVolume(this.value)">
            <span id="volLabel" style="font-size: 11px; font-family: 'JetBrains Mono';">65%</span>
          </div>
        </div>
      </div>

    </div>

    <!-- TAB 3: BASH TERMINAL -->
    <div id="tabTerminal" class="tab-page">
      <div class="cyber-card">
        <div class="card-title-bar">
          <span>ARCH LINUX SHELL (LIVE)</span>
          <button onclick="clearTerminal()" style="background: none; border: 1px solid var(--border-cyan); color: var(--cyan); font-family: 'Orbitron'; font-size: 9px; padding: 2px 8px; border-radius: 4px;">CLEAR</button>
        </div>
        <div class="term-window" id="terminalOutput">luna@workstation:~$ ready for remote commands...</div>
        <div class="input-row" style="margin-top: 10px;">
          <input type="text" id="termInput" class="cyber-input" style="font-family: 'JetBrains Mono'; font-size: 12px;" placeholder="e.g. uname -a, git status, uptime..." autocomplete="off">
          <button class="cyber-btn-icon" onclick="execTerminal()" title="Run Command">
            <svg width="20" height="20" fill="none" stroke="currentColor" stroke-width="2" viewBox="0 0 24 24"><polygon points="5 3 19 12 5 21 5 3"/></svg>
          </button>
        </div>
        <!-- Quick Script Buttons -->
        <div class="chip-scroll" style="margin-top: 10px;">
          <div class="cyber-chip" onclick="quickTerm('sensors')">🌡️ Sensors</div>
          <div class="cyber-chip" onclick="quickTerm('uptime -p')">⏱️ Uptime</div>
          <div class="cyber-chip" onclick="quickTerm('free -h')">💾 Free RAM</div>
          <div class="cyber-chip" onclick="quickTerm('git status')">🐙 Git Status</div>
          <div class="cyber-chip" onclick="quickTerm('docker ps')">🐳 Docker</div>
          <div class="cyber-chip" onclick="quickTerm('ip route get 1')">🌐 Network</div>
        </div>
      </div>
    </div>

    <!-- TAB 4: TELEMETRY & VITALS -->
    <div id="tabVitals" class="tab-page">
      <div class="cyber-card">
        <div class="card-title-bar">
          <span>LIVE HARDWARE GAUGES</span>
          <span style="color: var(--neon-emerald);">SYNC ACTIVE</span>
        </div>
        
        <div style="display: flex; flex-direction: column; gap: 14px;">
          <div>
            <div style="display: flex; justify-content: space-between; font-size: 12px; margin-bottom: 4px;">
              <span>CPU UTILIZATION</span>
              <span id="meterCpuText" style="color: var(--cyan); font-family: 'JetBrains Mono'; font-weight: 700;">--%</span>
            </div>
            <div style="height: 8px; background: rgba(255,255,255,0.1); border-radius: 4px; overflow: hidden;">
              <div id="meterCpuBar" style="height: 100%; width: 0%; background: linear-gradient(90deg, #0077ff, var(--cyan)); transition: width 0.4s;"></div>
            </div>
          </div>

          <div>
            <div style="display: flex; justify-content: space-between; font-size: 12px; margin-bottom: 4px;">
              <span>SYSTEM MEMORY (RAM)</span>
              <span id="meterRamText" style="color: var(--cyan); font-family: 'JetBrains Mono'; font-weight: 700;">--%</span>
            </div>
            <div style="height: 8px; background: rgba(255,255,255,0.1); border-radius: 4px; overflow: hidden;">
              <div id="meterRamBar" style="height: 100%; width: 0%; background: linear-gradient(90deg, var(--cyan), var(--neon-emerald)); transition: width 0.4s;"></div>
            </div>
          </div>

          <div>
            <div style="display: flex; justify-content: space-between; font-size: 12px; margin-bottom: 4px;">
              <span>NVME DISK ALLOCATION</span>
              <span id="meterDiskText" style="color: var(--cyan); font-family: 'JetBrains Mono'; font-weight: 700;">--%</span>
            </div>
            <div style="height: 8px; background: rgba(255,255,255,0.1); border-radius: 4px; overflow: hidden;">
              <div id="meterDiskBar" style="height: 100%; width: 0%; background: linear-gradient(90deg, #8b5cf6, var(--cyan)); transition: width 0.4s;"></div>
            </div>
          </div>

          <div>
            <div style="display: flex; justify-content: space-between; font-size: 12px; margin-bottom: 4px;">
              <span>MOBILE BATTERY TELEMETRY</span>
              <span id="meterBatText" style="color: var(--neon-emerald); font-family: 'JetBrains Mono'; font-weight: 700;">100%</span>
            </div>
            <div style="height: 8px; background: rgba(255,255,255,0.1); border-radius: 4px; overflow: hidden;">
              <div id="meterBatBar" style="height: 100%; width: 100%; background: var(--neon-emerald); transition: width 0.4s;"></div>
            </div>
          </div>
        </div>
      </div>
    </div>

    <!-- TAB 5: SETTINGS & API KEYS -->
    <div id="tabSettings" class="tab-page">
      <div class="cyber-card">
        <div class="card-title-bar">
          <span>AI MODELS & API KEYS</span>
        </div>

        <div class="setting-group">
          <label class="setting-label">AI PROVIDER MODE</label>
          <select id="settingProvider" class="setting-select" onchange="saveSettings()">
            <option value="auto">Auto-Switch (Gemini ⚡ Groq Failover)</option>
            <option value="gemini">Google Gemini AI (Direct)</option>
            <option value="groq">Groq Cloud (Ultra Fast Llama 3.3)</option>
            <option value="openrouter">OpenRouter Gateway</option>
            <option value="openai">OpenAI (GPT-4o Mini)</option>
            <option value="local">Local Ollama</option>
          </select>
        </div>

        <div class="setting-group">
          <label class="setting-label">ACTIVE AI MODEL</label>
          <select id="settingModel" class="setting-select" onchange="saveSettings()">
            <option value="gemini-3.5-flash-lite">Gemini 3.5 Flash Lite (Ultra-Fast Google)</option>
            <option value="gemini-3.8-flash">Gemini 3.8 Flash (High Capability)</option>
            <option value="llama-3.3-70b-versatile">Llama 3.3 70B (Groq Lightning)</option>
            <option value="llama-3.1-8b-instant">Llama 3.1 8B Instant (Groq Ultra-Fast)</option>
            <option value="gpt-4o-mini">GPT-4o Mini (OpenAI)</option>
            <option value="google/gemini-2.0-flash-001">Gemini 2.0 Flash (OpenRouter)</option>
          </select>
        </div>

        <div class="setting-group">
          <label class="setting-label">GOOGLE GEMINI API KEY</label>
          <input type="password" id="keyGemini" class="setting-input" placeholder="AIzaSy..." onchange="saveSettings()">
        </div>

        <div class="setting-group">
          <label class="setting-label">GROQ API KEY</label>
          <input type="password" id="keyGroq" class="setting-input" placeholder="gsk_..." onchange="saveSettings()">
        </div>

        <div class="setting-group">
          <label class="setting-label">OPENAI API KEY</label>
          <input type="password" id="keyOpenAI" class="setting-input" placeholder="sk-proj-..." onchange="saveSettings()">
        </div>

        <div class="setting-group">
          <label class="setting-label">OPENROUTER API KEY</label>
          <input type="password" id="keyOpenRouter" class="setting-input" placeholder="sk-or-..." onchange="saveSettings()">
        </div>
      </div>

      <div class="cyber-card">
        <div class="card-title-bar">
          <span>HOST & OVERLAY CONFIGURATION</span>
        </div>

        <div class="setting-group">
          <label class="setting-label">WORKSTATION IP ADDRESS</label>
          <div style="display: flex; gap: 8px;">
            <input type="text" id="settingIp" class="setting-input" value="{host_ip}" style="flex: 1;">
            <button onclick="pingWorkstation()" style="background: rgba(0, 240, 255, 0.2); border: 1px solid var(--cyan); color: var(--cyan); font-family: 'Orbitron'; font-size: 10px; padding: 0 12px; border-radius: 8px; cursor: pointer;">PING</button>
          </div>
        </div>

        <div class="toggle-row">
          <div>
            <div style="font-weight: 600; font-size: 13px;">Floating Arc Reactor HUD</div>
            <div style="font-size: 10px; color: var(--text-muted);">Overlay widget on top of all Android apps</div>
          </div>
          <label class="cyber-switch">
            <input type="checkbox" id="toggleOverlay" onchange="handleOverlayToggle(this.checked)">
            <span class="slider"></span>
          </label>
        </div>

        <div class="toggle-row">
          <div>
            <div style="font-weight: 600; font-size: 13px;">Mobile Audio Output</div>
            <div style="font-size: 10px; color: var(--text-muted);">Play AI speech on phone (vs laptop speakers)</div>
          </div>
          <label class="cyber-switch">
            <input type="checkbox" id="toggleSpeaker" checked onchange="saveSettings()">
            <span class="slider"></span>
          </label>
        </div>

        <div class="toggle-row">
          <div>
            <div style="font-weight: 600; font-size: 13px;">Haptic Feedback</div>
            <div style="font-size: 10px; color: var(--text-muted);">Vibrate on voice and command execution</div>
          </div>
          <label class="cyber-switch">
            <input type="checkbox" id="toggleHaptic" checked onchange="saveSettings()">
            <span class="slider"></span>
          </label>
        </div>

        <div style="margin-top: 14px;">
          <button onclick="saveSettings(); triggerHaptic(80); alert('Settings synchronized with Luna OS!');" style="width: 100%; background: linear-gradient(90deg, #0077ff, var(--cyan)); color: #000814; font-family: 'Orbitron'; font-weight: 800; font-size: 12px; padding: 12px; border: none; border-radius: 10px; cursor: pointer;">
            SAVE & SYNC CONFIGURATION
          </button>
        </div>
      </div>
    </div>

  </main>

  <!-- BOTTOM NAVIGATION DECK -->
  <nav class="bottom-deck">
    <button class="nav-btn active" id="btnNavHome" onclick="switchTab('tabHome')">
      <svg fill="none" stroke="currentColor" stroke-width="2" viewBox="0 0 24 24"><circle cx="12" cy="12" r="10"/><circle cx="12" cy="12" r="4"/><line x1="4.93" y1="4.93" x2="9.17" y2="9.17"/><line x1="14.83" y1="14.83" x2="19.07" y2="19.07"/><line x1="14.83" y1="9.17" x2="19.07" y2="4.93"/><line x1="4.93" y1="19.07" x2="9.17" y2="14.83"/></svg>
      <span>REACTOR</span>
    </button>
    <button class="nav-btn" id="btnNavControls" onclick="switchTab('tabControls')">
      <svg fill="none" stroke="currentColor" stroke-width="2" viewBox="0 0 24 24"><rect x="3" y="3" width="7" height="7"/><rect x="14" y="3" width="7" height="7"/><rect x="14" y="14" width="7" height="7"/><rect x="3" y="14" width="7" height="7"/></svg>
      <span>MATRIX</span>
    </button>
    <button class="nav-btn" id="btnNavTerminal" onclick="switchTab('tabTerminal')">
      <svg fill="none" stroke="currentColor" stroke-width="2" viewBox="0 0 24 24"><polyline points="4 17 10 11 4 5"/><line x1="12" y1="19" x2="20" y2="19"/></svg>
      <span>SHELL</span>
    </button>
    <button class="nav-btn" id="btnNavVitals" onclick="switchTab('tabVitals')">
      <svg fill="none" stroke="currentColor" stroke-width="2" viewBox="0 0 24 24"><path d="M22 12h-4l-3 9L9 3l-3 9H2"/></svg>
      <span>VITALS</span>
    </button>
    <button class="nav-btn" id="btnNavSettings" onclick="switchTab('tabSettings')">
      <svg fill="none" stroke="currentColor" stroke-width="2" viewBox="0 0 24 24"><circle cx="12" cy="12" r="3"/><path d="M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 0 1 0 2.83 2 2 0 0 1-2.83 0l-.06-.06a1.65 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 1.51V21a2 2 0 0 1-2 2 2 2 0 0 1-2-2v-.09A1.65 1.65 0 0 0 9 19.4a1.65 1.65 0 0 0-1.82.33l-.06.06a2 2 0 0 1-2.83 0 2 2 0 0 1 0-2.83l.06-.06a1.65 1.65 0 0 0 .33-1.82 1.65 1.65 0 0 0-1.51-1H3a2 2 0 0 1-2-2 2 2 0 0 1 2-2h.09A1.65 1.65 0 0 0 4.6 9a1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 0 1 0-2.83 2 2 0 0 1 2.83 0l.06.06a1.65 1.65 0 0 0 1.82.33H9a1.65 1.65 0 0 0 1-1.51V3a2 2 0 0 1 2-2 2 2 0 0 1 2 2v.09a1.65 1.65 0 0 0 1 1.51 1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 0 1 2.83 0 2 2 0 0 1 0 2.83l-.06.06a1.65 1.65 0 0 0-.33 1.82V9a1.65 1.65 0 0 0 1.51 1H21a2 2 0 0 1 2 2 2 2 0 0 1-2 2h-.09a1.65 1.65 0 0 0-1.51 1z"/></svg>
      <span>CONFIG</span>
    </button>
  </nav>

  <script>
    // State Variables
    let isListening = false;
    let recognition = null;

    // BOOT SEQUENCE SIMULATION
    function runBoot() {{
      const bar = document.getElementById("bootProgressBar");
      const term = document.getElementById("bootTerminal");
      const screen = document.getElementById("bootScreen");

      const logs = [
        "[00.012] NEURAL KERNEL INITIALIZATION... ACTIVE",
        "[00.180] STABILIZING QUANTUM LINK TO {host_ip}... CONNECTED",
        "[00.390] SYNCHRONIZING WORKSTATION HYPRLAND AGENTS... OK",
        "[00.680] CALIBRATING DUAL-PHASE ARC REACTOR CORE... 100%",
        "[01.000] LUNA OS X DECK READY. WELCOME ARUNACHALAM."
      ];

      let progress = 0;
      let logIndex = 0;
      const interval = setInterval(() => {{
        progress += 4;
        bar.style.width = progress + "%";
        if (progress % 24 === 0 && logIndex < logs.length) {{
          term.innerHTML += "<br>" + logs[logIndex];
          term.scrollTop = term.scrollHeight;
          logIndex++;
        }}
        if (progress >= 100) {{
          clearInterval(interval);
          setTimeout(() => {{
            skipBoot();
          }}, 300);
        }}
      }}, 35);
    }}

    function skipBoot() {{
      const screen = document.getElementById("bootScreen");
      screen.style.opacity = "0";
      setTimeout(() => {{
        screen.style.visibility = "hidden";
      }}, 600);
    }}

    // TAB SWITCHER
    function switchTab(tabId) {{
      triggerHaptic(20);
      document.querySelectorAll(".tab-page").forEach(p => p.classList.remove("active"));
      document.querySelectorAll(".nav-btn").forEach(b => b.classList.remove("active"));
      
      document.getElementById(tabId).classList.add("active");
      
      const navMap = {{
        tabHome: "btnNavHome",
        tabControls: "btnNavControls",
        tabTerminal: "btnNavTerminal",
        tabVitals: "btnNavVitals",
        tabSettings: "btnNavSettings"
      }};
      if (navMap[tabId]) {{
        document.getElementById(navMap[tabId]).classList.add("active");
      }}
    }}

    // HAPTIC BRIDGE
    function triggerHaptic(ms) {{
      try {{
        if (document.getElementById("toggleHaptic").checked) {{
          if (window.AndroidNative && window.AndroidNative.vibrate) {{
            window.AndroidNative.vibrate(ms);
          }} else if (navigator.vibrate) {{
            navigator.vibrate(ms);
          }}
        }}
      }} catch (e) {{}}
    }}

    // SPEECH RECOGNITION SETUP
    function initSpeech() {{
      if ('webkitSpeechRecognition' in window || 'SpeechRecognition' in window) {{
        const SpeechRec = window.SpeechRecognition || window.webkitSpeechRecognition;
        recognition = new SpeechRec();
        recognition.continuous = false;
        recognition.interimResults = false;
        recognition.lang = 'en-US';

        recognition.onstart = () => {{
          isListening = true;
          setReactorState("listening", "LISTENING TO ARUNACHALAM...");
        }};
        recognition.onresult = (event) => {{
          const transcript = event.results[0][0].transcript;
          document.getElementById("commandInput").value = transcript;
          sendAICommand(transcript);
        }};
        recognition.onerror = () => {{
          setReactorState("idle", "TAP REACTOR TO COMMAND LUNA");
          isListening = false;
        }};
        recognition.onend = () => {{
          isListening = false;
          if (!document.getElementById("arcReactor").classList.contains("reactor-thinking")) {{
            setReactorState("idle", "TAP REACTOR TO COMMAND LUNA");
          }}
        }};
      }}
    }}

    function handleReactorClick() {{
      triggerHaptic(40);
      if (!recognition) initSpeech();
      if (!recognition) {{
        alert("Microphone speech recognition not supported. Please use text input or install LunaController.apk!");
        return;
      }}
      try {{
        if (isListening) {{
          recognition.stop();
        }} else {{
          recognition.start();
        }}
      }} catch (e) {{
        recognition.stop();
      }}
    }}

    function setReactorState(state, text) {{
      const reactor = document.getElementById("arcReactor");
      const statusLabel = document.getElementById("reactorStatusText");
      reactor.className = "arc-reactor-wrapper";
      
      if (state === "listening") reactor.classList.add("reactor-listening");
      if (state === "thinking") reactor.classList.add("reactor-thinking");
      if (state === "speaking") reactor.classList.add("reactor-speaking");

      statusLabel.innerText = text;
    }}

    function renderSpeechConsole(userText, lunaText) {{
      const speechConsole = document.getElementById("speechConsole");
      speechConsole.textContent = "";
      if (userText !== null) {{
        const uLabel = document.createElement("span");
        uLabel.className = "speech-label";
        uLabel.textContent = "You:";
        speechConsole.appendChild(uLabel);
        speechConsole.appendChild(document.createTextNode(userText + "\\n"));
      }}
      const lLabel = document.createElement("span");
      lLabel.className = "speech-label";
      lLabel.textContent = "Luna:";
      speechConsole.appendChild(lLabel);
      speechConsole.appendChild(document.createTextNode(lunaText));
    }}

    // SEND COMMAND TO PC LUNA
    async function sendAICommand(query) {{
      if (!query || !query.trim()) return;
      triggerHaptic(30);
      setReactorState("thinking", "NEURAL CORE PROCESSING...");

      const speechConsole = document.getElementById("speechConsole");
      renderSpeechConsole(query, "Thinking...");

      const keys = getStoredSettings();

      try {{
        const res = await fetch("/api/luna/command", {{
          method: "POST",
          headers: {{ "Content-Type": "application/json" }},
          body: JSON.stringify({{
            command: query,
            activeView: "mobile_reactor",
            geminiKey: keys.geminiKey,
            groqKey: keys.groqKey,
            openaiKey: keys.openaiKey,
            openRouterKey: keys.openRouterKey,
            modelSelection: keys.model,
            activeProvider: keys.provider || "auto"
          }})
        }});

        const data = await res.json();
        const speech = data.speech || "Command acknowledged.";
        renderSpeechConsole(query, speech);

        setReactorState("speaking", "LUNA TRANSMITTING...");

        // Speech Audio Output
        const speakOnPhone = document.getElementById("toggleSpeaker").checked;
        if (speakOnPhone) {{
          playSpeech(speech);
        }} else {{
          // Play through laptop workstation speakers
          fetch("/api/tts/play_local", {{
            method: "POST",
            headers: {{ "Content-Type": "application/json" }},
            body: JSON.stringify({{ text: speech, provider: "edge" }})
          }}).catch(console.error);
        }}

        // Execute returned system command only if backend has not already executed it
        if (data.sysCommand && data.sysCommand.trim() !== "" && !data.alreadyExecuted) {{
          fetch("/api/luna/execute", {{
            method: "POST",
            headers: {{ "Content-Type": "application/json" }},
            body: JSON.stringify({{ sysCommand: data.sysCommand, category: data.action || "RAW_COMMAND" }})
          }}).catch(console.error);
        }}

        setTimeout(() => {{
          setReactorState("idle", "TAP REACTOR TO COMMAND LUNA");
        }}, 4000);

      }} catch (e) {{
        speechConsole.textContent += "\\n[Workstation link offline]: " + e.message;
        setReactorState("idle", "WORKSTATION LINK OFFLINE");
      }}
    }}

    function sendInputText() {{
      const input = document.getElementById("commandInput");
      const text = input.value.trim();
      if (text) {{
        input.value = "";
        sendAICommand(text);
      }}
    }}

    document.getElementById("commandInput").addEventListener("keydown", (e) => {{
      if (e.key === "Enter") sendInputText();
    }});

    // MOBILE NEURAL AUDIO ENGINE (EDGE-TTS WITH HTML5 AUDIO UNLOCK)
    let mobileAudio = new Audio();
    let mobileAudioUnlocked = false;
    let currentAudioUrl = null;
    let lastSpokenText = "";

    function unlockAudioContext() {{
      if (!mobileAudioUnlocked) {{
        mobileAudio.play().then(() => {{
          mobileAudio.pause();
          mobileAudioUnlocked = true;
        }}).catch(() => {{}});
      }}
    }}
    window.addEventListener("touchstart", unlockAudioContext, {{ once: true, passive: true }});
    window.addEventListener("click", unlockAudioContext, {{ once: true }});

    async function playSpeech(text) {{
      if (!text) return;
      lastSpokenText = text;
      const btnPlay = document.getElementById("btnPlaySpeech");
      if (btnPlay) {{
        btnPlay.style.display = "inline-block";
        btnPlay.innerText = "🔊 PLAYING...";
      }}

      // 1. Check native Android APK bridge
      if (window.AndroidNative && window.AndroidNative.speak) {{
        try {{
          window.AndroidNative.speak(text);
          if (btnPlay) btnPlay.innerText = "▶ REPLAY";
          return;
        }} catch(e) {{}}
      }}

      // 2. Play high-fidelity Edge-TTS Neural Audio via HTML5 Audio
      try {{
        const res = await fetch("/api/tts", {{
          method: "POST",
          headers: {{ "Content-Type": "application/json" }},
          body: JSON.stringify({{
            text: text,
            provider: "edge",
            voiceId: "en-US-AriaNeural"
          }})
        }});

        if (res.ok) {{
          const blob = await res.blob();
          if (currentAudioUrl) URL.revokeObjectURL(currentAudioUrl);
          currentAudioUrl = URL.createObjectURL(blob);
          mobileAudio.src = currentAudioUrl;

          mobileAudio.onplay = () => {{
            setReactorState("speaking", "LUNA TRANSMITTING...");
            if (btnPlay) btnPlay.innerText = "🔊 SPEAKING";
          }};
          mobileAudio.onended = () => {{
            setReactorState("idle", "TAP REACTOR TO COMMAND LUNA");
            if (btnPlay) btnPlay.innerText = "▶ REPLAY";
          }};
          mobileAudio.onerror = () => {{
            if (btnPlay) btnPlay.innerText = "▶ TAP TO PLAY";
            fallbackSpeechSynth(text);
          }};

          const playPromise = mobileAudio.play();
          if (playPromise !== undefined) {{
            playPromise.catch(err => {{
              console.warn("Mobile autoplay policy blocked direct play:", err);
              if (btnPlay) btnPlay.innerText = "▶ TAP TO PLAY";
            }});
          }}
          return;
        }}
      }} catch (err) {{
        console.warn("Edge-TTS fetch error:", err);
      }}

      // 3. Fallback to Web Speech API
      fallbackSpeechSynth(text);
    }}

    function fallbackSpeechSynth(text) {{
      if ('speechSynthesis' in window) {{
        try {{
          window.speechSynthesis.cancel();
          const utterance = new SpeechSynthesisUtterance(text);
          utterance.rate = 1.05;
          window.speechSynthesis.speak(utterance);
        }} catch (e) {{}}
      }}
    }}

    function replayAudio() {{
      triggerHaptic(30);
      unlockAudioContext();
      if (mobileAudio.src && currentAudioUrl) {{
        mobileAudio.currentTime = 0;
        mobileAudio.play().catch(() => {{
          if (lastSpokenText) playSpeech(lastSpokenText);
        }});
      }} else if (lastSpokenText) {{
        playSpeech(lastSpokenText);
      }}
    }}

    // SYSTEM CONTROLS
    async function execSystem(cmd, label) {{
      triggerHaptic(50);
      try {{
        await fetch("/api/luna/execute", {{
          method: "POST",
          headers: {{ "Content-Type": "application/json" }},
          body: JSON.stringify({{ sysCommand: cmd, category: "SYSTEM_MANAGEMENT" }})
        }});
        const speechConsole = document.getElementById("speechConsole");
        speechConsole.textContent = "";
        const labelEl = document.createElement("span");
        labelEl.className = "speech-label";
        labelEl.textContent = "Action:";
        speechConsole.appendChild(labelEl);
        speechConsole.appendChild(document.createTextNode("Executed " + label));
      }} catch (e) {{
        alert("Command failed: " + e.message);
      }}
    }}

    async function controlMedia(action) {{
      triggerHaptic(30);
      try {{
        await fetch("/api/agents/media", {{
          method: "POST",
          headers: {{ "Content-Type": "application/json" }},
          body: JSON.stringify({{ action: action }})
        }});
      }} catch (e) {{}}
    }}

    function setVolume(val) {{
      document.getElementById("volLabel").innerText = val + "%";
      execSystem(`wpctl set-volume @DEFAULT_AUDIO_SINK@ ${{val}}%`, `Volume ${{val}}%`);
    }}

    // TERMINAL RUNNER
    async function execTerminal() {{
      const input = document.getElementById("termInput");
      const cmd = input.value.trim();
      if (!cmd) return;
      input.value = "";
      quickTerm(cmd);
    }}

    async function quickTerm(cmd) {{
      triggerHaptic(20);
      const out = document.getElementById("terminalOutput");
      out.innerText += "\\n$ " + cmd + "\\n";
      out.scrollTop = out.scrollHeight;

      try {{
        const res = await fetch("/api/agents/terminal", {{
          method: "POST",
          headers: {{ "Content-Type": "application/json" }},
          body: JSON.stringify({{ command: cmd }})
        }});
        const data = await res.json();
        out.innerText += (data.stdout || data.stderr || "[Executed with no output]") + "\\n";
        out.scrollTop = out.scrollHeight;
      }} catch (e) {{
        out.innerText += "[Terminal Error]: " + e.message + "\\n";
      }}
    }}

    function clearTerminal() {{
      document.getElementById("terminalOutput").innerText = "luna@workstation:~$ ";
    }}

    document.getElementById("termInput").addEventListener("keydown", (e) => {{
      if (e.key === "Enter") execTerminal();
    }});

    // TELEMETRY REFRESH
    async function updateVitals() {{
      try {{
        const res = await fetch("/api/agents/device/telemetry");
        if (res.ok) {{
          const data = await res.json();
          const cpu = Math.round(data.cpu);
          const ram = Math.round(data.ram);
          const disk = Math.round(data.disk);

          document.getElementById("vitalCpu").innerText = cpu + "%";
          document.getElementById("vitalRam").innerText = ram + "%";

          document.getElementById("meterCpuText").innerText = cpu + "%";
          document.getElementById("meterCpuBar").style.width = cpu + "%";

          document.getElementById("meterRamText").innerText = ram + "%";
          document.getElementById("meterRamBar").style.width = ram + "%";

          document.getElementById("meterDiskText").innerText = disk + "%";
          document.getElementById("meterDiskBar").style.width = disk + "%";
        }}

        // Phone battery from native bridge
        let bat = 100;
        if (window.AndroidNative && window.AndroidNative.getBatteryPercent) {{
          bat = window.AndroidNative.getBatteryPercent();
        }}
        document.getElementById("vitalBat").innerText = bat + "%";
        document.getElementById("meterBatText").innerText = bat + "%";
        document.getElementById("meterBatBar").style.width = bat + "%";

      }} catch (e) {{}}
    }}
    setInterval(updateVitals, 2500);
    updateVitals();

    // SETTINGS STORAGE
    function saveSettings() {{
      const settings = {{
        provider: document.getElementById("settingProvider") ? document.getElementById("settingProvider").value : "auto",
        model: document.getElementById("settingModel").value,
        geminiKey: document.getElementById("keyGemini").value,
        groqKey: document.getElementById("keyGroq").value,
        openaiKey: document.getElementById("keyOpenAI").value,
        openRouterKey: document.getElementById("keyOpenRouter").value,
        speaker: document.getElementById("toggleSpeaker").checked,
        haptic: document.getElementById("toggleHaptic").checked
      }};
      localStorage.setItem("luna_mobile_settings", JSON.stringify(settings));
      document.getElementById("audioRouteLabel").innerText = settings.speaker ? "MOBILE SPEAKER" : "PC SPEAKERS";
    }}

    function getStoredSettings() {{
      try {{
        const raw = localStorage.getItem("luna_mobile_settings");
        return raw ? JSON.parse(raw) : {{}};
      }} catch (e) {{
        return {{}};
      }}
    }}

    function loadSettings() {{
      const s = getStoredSettings();
      if (s.provider && document.getElementById("settingProvider")) document.getElementById("settingProvider").value = s.provider;
      if (s.model) document.getElementById("settingModel").value = s.model;
      if (s.geminiKey) document.getElementById("keyGemini").value = s.geminiKey;
      if (s.groqKey) document.getElementById("keyGroq").value = s.groqKey;
      if (s.openaiKey) document.getElementById("keyOpenAI").value = s.openaiKey;
      if (s.openRouterKey) document.getElementById("keyOpenRouter").value = s.openRouterKey;
      if (s.speaker !== undefined) document.getElementById("toggleSpeaker").checked = s.speaker;
      if (s.haptic !== undefined) document.getElementById("toggleHaptic").checked = s.haptic;
      document.getElementById("audioRouteLabel").innerText = document.getElementById("toggleSpeaker").checked ? "MOBILE SPEAKER" : "PC SPEAKERS";
    }}

    function handleOverlayToggle(checked) {{
      triggerHaptic(50);
      if (window.AndroidNative && window.AndroidNative.toggleFloatingArcReactor) {{
        window.AndroidNative.toggleFloatingArcReactor(checked);
      }} else {{
        alert("Floating Arc Reactor HUD requires the installed Native Android APK!");
      }}
    }}

    function pingWorkstation() {{
      triggerHaptic(30);
      fetch("/api/health")
        .then(r => r.json())
        .then(d => alert("Workstation Connection: SUCCESS (Status: " + d.status + ")"))
        .catch(e => alert("Workstation Connection FAILED: " + e.message));
    }}

    // ON LOAD
    window.addEventListener("DOMContentLoaded", () => {{
      runBoot();
      loadSettings();
      initSpeech();
    }});
  </script>
</body>
</html>
"""
    return HTMLResponse(content=html)
