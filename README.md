<div align="center">

<img src="assets/readme-banner.jpg" alt="LUNA AI — Beyond chat. Into your system." width="100%" />

<br/><br/>

# LUNA AI

**Beyond chat. Into your system.**
*Autonomous personal AI operating system for Linux — native OS control, offline neural voice, mobile cyber port, and multi-agent developer automation.*

<br/>

[![Version](https://img.shields.io/badge/Version-2.2.0-ff3b47?style=for-the-badge)](https://github.com/Arunachalam-gojosaturo/Luna-ai/releases)
[![Platform](https://img.shields.io/badge/Platform-Arch_Linux_%7C_Multi--Linux-111827?style=for-the-badge&logo=linux&logoColor=white)](https://archlinux.org/)
[![AUR](https://img.shields.io/badge/AUR-luna--ai-1793d1?style=for-the-badge&logo=arch-linux&logoColor=white)](https://aur.archlinux.org/)
[![FastAPI](https://img.shields.io/badge/Backend-FastAPI-009688?style=for-the-badge&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![React 19](https://img.shields.io/badge/UI-React_19_+_Vite-61dafb?style=for-the-badge&logo=react&logoColor=black)](https://react.dev/)
[![Tauri & PyQt6](https://img.shields.io/badge/Desktop-PyQt6_%7C_Tauri_2-ff3b47?style=for-the-badge&logo=tauri&logoColor=white)](https://tauri.app/)
[![License](https://img.shields.io/badge/License-MIT-e2e8f0?style=for-the-badge)](LICENSE)

<br/>

[**Quick Install**](#-quick-installation) · [**Features**](#-core-capabilities) · [**Architecture**](#-architecture) · [**Showcase**](#-application-showcase) · [**Usage**](#-launching-luna-ai) · [**Roadmap**](#-roadmap)

</div>

---

## Why Luna AI?

> Most AI tools live inside a browser tab and stop at text.
> **Luna AI lives inside your operating system** — wired directly into Hyprland, system audio, local files, Git & GitHub, Android (ADB), WhatsApp, offline neural TTS, and a LAN mobile control portal.

- **Real OS-Level Control** — Launch apps, manage Hyprland workspaces, adjust PipeWire/PulseAudio volume and display brightness, capture screenshots, lock/suspend/reboot, and automate workflows.
- **100% Offline Voice Option** — Local **Kokoro-ONNX** neural speech synthesis with automatic fallback to Microsoft Edge TTS and ElevenLabs.
- **Multi-Provider Resilience** — Intelligent auto-failover across **Gemini**, **Groq**, **OpenAI**, **OpenRouter**, **GitHub Models**, **NVIDIA NIM**, **Cerebras**, and local **Ollama**.
- **Built-In Mobile Cyber Port** — Control your Linux workstation from your phone over Wi-Fi/hotspot via QR code pairing or the companion Android APK (`LunaController.apk`).
- **One Clean Installer (`Luna-Ai installer`)** — Universal multi-Linux setup with full system inspection, progress bars, verification suite, dry-run mode, logging, and clean uninstall.

---

## What's New in `v2.2.0`

- **Advanced `Luna-Ai installer`** (`install.sh` + Arch wrapper `install_arch_app.sh`):
  - Displays full system inspection (OS, kernel, arch, desktop/session, CPU/RAM, free disk, package manager, network & toolchain versions).
  - Pre-install plan preview, live progress bars, elapsed timers, status badges, persistent logs (`~/.cache/luna-ai/`), and detailed error traps.
  - Post-install verification suite checking launchers, `dist/index.html`, backend imports, desktop entry validation, and Kokoro models.
  - Full flag support: `--dry-run`, `--yes`, `--install-dir`, `--skip-system-deps`, `--skip-models`, `--skip-whatsapp`, `--skip-build`, `--with-service`, `--uninstall`, `--purge`, `--verbose`, `--no-color`.
- **Mobile Cyber Port** — Responsive LAN HUD served at `/mobile` with live QR pairing, system telemetry, media/volume sliders, power matrix, and APK download (`/download/luna.apk`).
- **Hyprland Desktop Macros & `luna-hypr`** — Wayland-native screen selection explainer, `fuzzel`/`rofi` fuzzy prompt overlay, global voice trigger, and project launch macros.
- **Developer Co-Pilot & Git Automation** — Automated repo creation, safe argv-based Git operations, transient token auth (no PATs stored in `.git/config`), and build/test workflows.
- **Hardening & Python 3.14 Compatibility** — Resolved 60+ bugs across backend, frontend, Tauri (`OnceLock<Mutex<...>>`), CLI, scripts, and packaging (`webrtcvad-wheels`, `audioop-lts`).

---

## Quick Installation

### Option 1 — Universal One-Line `Luna-Ai installer`
Supports **Arch Linux, Manjaro, EndeavourOS, Garuda, Artix, CachyOS, Ubuntu, Debian, Pop!\_OS, Linux Mint, Fedora, RHEL, Rocky, AlmaLinux, openSUSE, and Alpine**:

```bash
curl -sSL https://raw.githubusercontent.com/Arunachalam-gojosaturo/Luna-ai/main/install.sh | bash
```

### Option 2 — Local Clone with `Luna-Ai installer`

```bash
git clone https://github.com/Arunachalam-gojosaturo/Luna-ai.git
cd Luna-ai

# Preview system inspection & exact plan without making changes
./install.sh --dry-run

# Run full interactive installation
./install.sh
```

<details>
<summary><b>Installer Options & Flags</b></summary>

```bash
./install.sh --yes                  # Non-interactive install
./install.sh --dry-run              # Inspect system & preview plan only
./install.sh --install-dir DIR      # Custom installation path
./install.sh --skip-system-deps     # Skip OS package manager step
./install.sh --skip-models          # Skip Kokoro-ONNX model download (~350 MB)
./install.sh --skip-whatsapp        # Skip WhatsApp Node.js bridge deps
./install.sh --skip-build           # Skip npm install / frontend build
./install.sh --with-service         # Install systemd user service (luna-ai.service)
./install.sh --verbose              # Stream full subprocess output live
./install.sh --uninstall            # Remove launchers, desktop entry, icon, service
./install.sh --uninstall --purge    # Also remove models and installer logs
```

On Arch Linux, `./install_arch_app.sh` delegates directly to `./install.sh --distro arch "$@"`.

</details>

### Option 3 — Arch Linux AUR

```bash
yay -S luna-ai
# or
paru -S luna-ai
```

---

## Core Capabilities

| Subsystem | What It Does |
| :--- | :--- |
| **Multi-LLM Core** | Auto-switching router with failover across **Gemini**, **Groq (Llama 3.3)**, **OpenAI**, **OpenRouter**, **GitHub Models**, **NVIDIA NIM**, **Cerebras**, and offline **Ollama**. |
| **Offline & Cloud Voice** | **Kokoro-ONNX** local neural TTS (multi-language voice banks) with **Edge TTS** & **ElevenLabs** fallback; **Groq Whisper** & Google STT with background wake-word listening. |
| **Linux & Hyprland Control** | Workspace switching, window controls, volume/mute (`wpctl` / `pactl` / `amixer`), brightness (`brightnessctl` / `light`), screenshots (`hyprshot` / `grim`), media (`playerctl`), power actions, and `luna-hypr` global hotkeys. |
| **Mobile Cyber Port** | LAN web HUD (`/mobile`), QR pairing (`/api/network/info`), live telemetry, remote terminal, media controls, and downloadable `LunaController.apk`. |
| **Wireless Android (ADB)** | Auto-discovery, TCP/IP pairing, wireless `scrcpy` screen mirroring, lock-state-aware unlock, app launching, and input automation. |
| **Developer Co-Pilot & GitHub** | Repo monitoring, commit/PR/workflow inspection, Bearer-header PAT auth, autonomous repo creation, and safe argv-based Git workflows. |
| **WhatsApp Automation** | Baileys-based headless bridge with QR pairing, quoted-reply context, Opus voice replies via `ffmpeg`, and desktop macro triggers. |
| **Multi-Tier Memory** | SQLite WAL chat history (`~/.local/share/luna-os/`), local **ChromaDB** semantic memory, and optional **PostgreSQL + pgvector** ORM layer. |
| **Multiple Interfaces** | Native **PyQt6 QtWebEngine** app (`luna-ai` / `luna`), **Tauri 2** desktop shell, Rich **Terminal UI** (`luna-cli`), and Wayland quick-actions (`luna-hypr`). |

---

## Architecture

```mermaid
flowchart TD
    subgraph UI["User Interfaces"]
        D["PyQt6 / Tauri 2 Desktop (luna-ai)"]
        W["React 19 + Vite HUD"]
        C["Rich Terminal CLI (luna-cli)"]
        H["Hyprland Actions (luna-hypr)"]
        M["Mobile Cyber Port (/mobile + APK)"]
    end

    subgraph CORE["FastAPI Core — backend/main.py (:3000)"]
        API["REST & WebSocket API (/api/*, /api/ws/events)"]
        BR["LunaBrain & Planner"]
        CTX["ContextEngine (psutil + Hyprland + ADB)"]
        PM["ProviderManager (Auto-Failover)"]
    end

    subgraph LLM["AI Providers"]
        P1["Gemini · Groq · OpenAI"]
        P2["OpenRouter · GitHub · NVIDIA · Cerebras"]
        P3["Local Ollama (Offline)"]
    end

    subgraph AGENTS["Agents & Subsystems"]
        A1["Linux & Macro Agents"]
        A2["Developer Co-Pilot & Git/GitHub"]
        A3["Android ADB & scrcpy"]
        A4["WhatsApp Bridge (Node.js)"]
        A5["Package Manager (pacman/yay/paru/flatpak)"]
    end

    subgraph DATA["Memory & Audio"]
        MEM["SQLite WAL · ChromaDB · pgvector"]
        AUD["Kokoro-ONNX · Edge TTS · Groq Whisper STT"]
    end

    UI --> API
    API --> BR
    BR --> CTX
    BR --> PM
    PM --> LLM
    BR --> AGENTS
    BR --> DATA
```

---

## Application Showcase

<div align="center">

### Primary Desktop Interface
<a href="Preview/home.png"><img src="Preview/home.png" alt="Luna AI Home Interface" width="95%" /></a>

<br/><br/>

### Wireless Android Ecosystem & Mobile Pairing
<table>
  <tr>
    <td width="50%" align="center">
      <b>Android Device Controller</b><br/><br/>
      <a href="Preview/Androidcontroll.png"><img src="Preview/Androidcontroll.png" alt="Android Device Control" width="100%"/></a>
    </td>
    <td width="50%" align="center">
      <b>QR Code & Device Pairing</b><br/><br/>
      <a href="Preview/qr.png"><img src="Preview/qr.png" alt="QR Code & Device Connection" width="100%"/></a>
    </td>
  </tr>
</table>

<br/>

### Desktop Workspaces
<table>
  <tr>
    <td width="50%" align="center">
      <b>Telemetry & Voice Assistant</b><br/><br/>
      <a href="Preview/260722_03h48m48s_screenshot.png"><img src="Preview/260722_03h48m48s_screenshot.png" alt="Desktop Workspace" width="100%"/></a>
    </td>
    <td width="50%" align="center">
      <b>Chat & Execution Core</b><br/><br/>
      <a href="Preview/260723_04h36m02s_screenshot.png"><img src="Preview/260723_04h36m02s_screenshot.png" alt="Chat Workspace" width="100%"/></a>
    </td>
  </tr>
  <tr>
    <td width="50%" align="center">
      <b>Developer Workspace</b><br/><br/>
      <a href="Preview/260723_04h36m17s_screenshot.png"><img src="Preview/260723_04h36m17s_screenshot.png" alt="Developer Workspace" width="100%"/></a>
    </td>
    <td width="50%" align="center">
      <b>GitHub Monitor</b><br/><br/>
      <a href="Preview/260723_04h36m30s_screenshot.png"><img src="Preview/260723_04h36m30s_screenshot.png" alt="GitHub Dashboard" width="100%"/></a>
    </td>
  </tr>
  <tr>
    <td width="50%" align="center">
      <b>System Health & Diagnostics</b><br/><br/>
      <a href="Preview/260723_04h36m46s_screenshot.png"><img src="Preview/260723_04h36m46s_screenshot.png" alt="Health Hub" width="100%"/></a>
    </td>
    <td width="50%" align="center">
      <b>AI Provider & Key Settings</b><br/><br/>
      <a href="Preview/260723_04h37m02s_screenshot.png"><img src="Preview/260723_04h37m02s_screenshot.png" alt="Settings Panel" width="100%"/></a>
    </td>
  </tr>
  <tr>
    <td width="50%" align="center">
      <b>Audio VAD & Voice Telemetry</b><br/><br/>
      <a href="Preview/260723_04h37m15s_screenshot.png"><img src="Preview/260723_04h37m15s_screenshot.png" alt="Voice Telemetry" width="100%"/></a>
    </td>
    <td width="50%" align="center">
      <b>Wireless Screen Mirroring</b><br/><br/>
      <a href="Preview/260723_04h40m23s_screenshot.png"><img src="Preview/260723_04h40m23s_screenshot.png" alt="Screen Mirroring" width="100%"/></a>
    </td>
  </tr>
  <tr>
    <td width="100%" colspan="2" align="center">
      <b>Full Desktop Environment</b><br/><br/>
      <a href="Preview/260723_04h40m34s_screenshot.png"><img src="Preview/260723_04h40m34s_screenshot.png" alt="Full Desktop Environment" width="95%"/></a>
    </td>
  </tr>
</table>

</div>

---

## Configuration (`.env`)

The `Luna-Ai installer` automatically creates `.env` from `.env.example` (permissions `600`) without overwriting existing values:

```env
# AI Providers (configure one or more — auto-failover handles the rest)
GEMINI_API_KEY=your_gemini_api_key
GROQ_API_KEY=your_groq_api_key
OPENAI_API_KEY=your_openai_api_key
OPENROUTER_API_KEY=your_openrouter_api_key
NVIDIA_NIM_API_KEY=your_nvidia_key
CEREBRAS_API_KEY=your_cerebras_key

# Offline Local LLM & Voice
OLLAMA_URL=http://localhost:11434
OLLAMA_MODEL=luna-2.5b:latest
KOKORO_MODELS_DIR=~/.local/share/luna-ai/models

# Integrations
GITHUB_TOKEN=your_github_personal_access_token
ELEVENLABS_API_KEY=your_elevenlabs_api_key
LUNA_MOBILE_PIN=your_optional_android_unlock_pin

# Backend Server
LUNA_HOST=127.0.0.1
LUNA_PORT=3000
```

> **Security Note:** Keep `LUNA_HOST=127.0.0.1` on untrusted networks. Enable LAN binding (`0.0.0.0`, used by `luna_desktop.py` for the Mobile Cyber Port) only on trusted local Wi-Fi/hotspots.

---

## Launching Luna AI

```bash
# 1. Native PyQt6 desktop application
luna-ai          # or short alias: luna

# 2. Enhanced terminal CLI
luna-cli

# 3. Hyprland quick-action controller
luna-hypr --selection    # Explain/answer highlighted text
luna-hypr --explain      # Explain error or code snippet from clipboard
luna-hypr --prompt       # Interactive fuzzel/rofi overlay prompt
luna-hypr --voice        # Trigger microphone voice capture

# 4. Run backend directly for development
uvicorn backend.main:app --host 127.0.0.1 --port 3000
```

### Recommended Hyprland Keybindings (`~/.config/hypr/hyprland.conf`)

```ini
bind = $mainMod, SPACE, exec, luna-hypr --selection
bind = $mainMod SHIFT, SPACE, exec, luna-hypr --prompt
bind = $mainMod, V, exec, luna-hypr --voice
```

---

## Repository Structure

```text
Luna-ai/
├── assets/
│   ├── readme-banner.jpg         # README header banner
│   ├── deskopticon.png           # Application icon (desktop / launchers)
│   └── luna-logo.png             # Brand logo
├── backend/
│   ├── agents/                   # developer_copilot, linux, git, github, macro, package_manager, whatsapp
│   ├── api/                      # routes, agents, ws, mobile_portal
│   ├── config/                   # XDG-compliant path resolution
│   ├── core/                     # brain, brain_v2, planner, decision_engine, context_engine, task_manager, voice_agent
│   ├── memory/                   # SQLite WAL chat history, ChromaDB vector memory, optional pgvector ORM
│   ├── providers/                # Multi-provider LLM router with auto-failover
│   ├── tools/                    # Agent tool registry
│   ├── utils/                    # ADB manager, system control, audio diagnostics
│   ├── voice/                    # Kokoro-ONNX / Edge TTS / ElevenLabs & Whisper STT
│   └── main.py                   # FastAPI ASGI entrypoint
├── public/                       # Static assets & LunaController.apk
├── scripts/                      # luna_hypr_ai.sh, luna_macro.py, read_web.py
├── src/                          # React 19 + TypeScript + Tailwind v4 HUD
├── src-tauri/                    # Tauri 2 desktop shell (Rust)
├── Preview/                      # Screenshots gallery
├── install.sh                    # Luna-Ai installer (universal multi-Linux)
├── install_arch_app.sh           # Arch Linux wrapper for Luna-Ai installer
├── luna_desktop.py               # Native PyQt6 QtWebEngine launcher
├── luna_cli_enhanced.py          # Rich terminal TUI CLI
├── PKGBUILD / .SRCINFO           # Arch Linux AUR packaging
├── pyproject.toml                # Python package metadata & entry points
└── requirements.txt              # Python runtime dependencies
```

---

## Roadmap

- [x] Continuous voice & wake-word engine (Kokoro-ONNX offline + Edge TTS + Groq Whisper STT)
- [x] Deep Arch Linux & Hyprland control (`luna-hypr`, macros, PipeWire/brightness/power)
- [x] Mobile Cyber Port (`/mobile`, QR pairing, `LunaController.apk`)
- [x] Wireless Android ADB bridge & `scrcpy` mirroring
- [x] Level 4 Developer Co-Pilot & GitHub workspace
- [x] Advanced universal `Luna-Ai installer` with inspection, verification, and dry-run
- [ ] Local token auth & pairing PIN for Mobile Cyber Port and WhatsApp JID allowlist
- [ ] Real-time screen vision & multimodal understanding
- [ ] Plugin & agent workflow marketplace
- [ ] Cross-device encrypted state sync

---

## Creator & Contact

**Arunachalam** — Founder & Lead Architect

- GitHub: [github.com/Arunachalam-gojosaturo](https://github.com/Arunachalam-gojosaturo)
- LinkedIn: [linkedin.com/in/arunachalam-arch](https://www.linkedin.com/in/arunachalam-arch/)
- Email: [arunachalamthehacker@gmail.com](mailto:arunachalamthehacker@gmail.com)

---

## Contributing & License

Contributions, issues, and feature requests are welcome via [GitHub Issues](https://github.com/Arunachalam-gojosaturo/Luna-ai/issues) and pull requests.

Released under the **MIT License** — see [LICENSE](LICENSE).
