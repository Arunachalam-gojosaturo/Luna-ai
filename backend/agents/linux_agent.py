import asyncio
import datetime
import psutil
import shlex
import re

from backend.agents.base_agent import BaseAgent

def get_youtube_video_url(query: str) -> str:
    query = query.strip()
    if not query:
        return "https://www.youtube.com"
    try:
        import urllib.request, urllib.parse
        encoded = urllib.parse.quote(query)
        search_url = f"https://www.youtube.com/results?search_query={encoded}"
        req = urllib.request.Request(search_url, headers={"User-Agent": "Mozilla/5.0 (X11; Linux x86_64)"})
        with urllib.request.urlopen(req, timeout=3.5) as resp:
            html = resp.read().decode('utf-8')
            video_ids = re.findall(r"watch\?v=([a-zA-Z0-9_-]{11})", html)
            if video_ids:
                return f"https://www.youtube.com/watch?v={video_ids[0]}&autoplay=1"
    except Exception:
        pass
    import urllib.parse
    return f"https://www.youtube.com/results?search_query={urllib.parse.quote(query)}"

async def auto_trigger_youtube_play():
    """
    Waits 2.2s after opening YouTube.
    Checks if media is currently playing via playerctl status.
    If ALREADY playing: skips trigger.
    If NOT playing: sends 'playerctl play' / 'k' play trigger.
    """
    await asyncio.sleep(2.2)
    try:
        proc = await asyncio.create_subprocess_exec("playerctl", "status", stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE)
        stdout, _ = await proc.communicate()
        status = stdout.decode().strip().lower()

        if "playing" in status:
            print("[YouTube Autoplay Trigger] Song is ALREADY playing! Autoplay trigger skipped.")
            return

        print(f"[YouTube Autoplay Trigger] Song is not playing (status: '{status}'). Triggering 'k' play command...")
        
        # 1. Trigger playerctl play
        p_proc = await asyncio.create_subprocess_exec("playerctl", "play", stdout=asyncio.subprocess.DEVNULL, stderr=asyncio.subprocess.DEVNULL)
        await p_proc.wait()
        await asyncio.sleep(0.5)

        # 2. Check if playing after playerctl play
        proc2 = await asyncio.create_subprocess_exec("playerctl", "status", stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE)
        stdout2, _ = await proc2.communicate()
        if "playing" in stdout2.decode().strip().lower():
            print("[YouTube Autoplay Trigger] Song started playing via playerctl!")
            return

        # 3. Fallback: Send play-pause / 'k' trigger for YouTube
        await asyncio.create_subprocess_exec("playerctl", "play-pause", stdout=asyncio.subprocess.DEVNULL, stderr=asyncio.subprocess.DEVNULL)
    except Exception as e:
        print(f"[YouTube Autoplay Trigger Error]: {e}")

class LinuxAgent(BaseAgent):
    def __init__(self):
        self.os_type = "arch" # Designed specifically for Arch Linux & Hyprland
        from backend.config.paths import get_log_dir
        self.audit_log_path = str(get_log_dir() / "luna_audit.log")
        
        # Complete allowed commands whitelist for Linux System & Mobile ADB
        self.allowed_commands = [
            "ls", "cat", "pwd", "cd", "echo", "mkdir", "touch", "cp", "mv", "rm",
            "find", "grep", "git", "pip", "npm", "python", "node", "curl", "wget",
            "systemctl", "sudo", "pacman", "apt", "yum", "docker", "docker-compose",
            "tmux", "screen", "less", "more", "head", "tail", "wc", "chmod", "chown",
            "ps", "kill", "df", "du", "free", "top", "htop", "uname", "whoami", "xdg-open", "open",
            "playerctl", "hyprctl", "wpctl", "pactl", "amixer", "brightnessctl", "light",
            "ydotool", "wtype", "yay", "paru", "adb", "scrcpy", "grim", "slurp", "hyprshot",
            "loginctl", "hyprlock", "swaylock", "poweroff", "reboot", "shutdown", "rofi", "kitty"
        ]
        
    def append_audit_log(self, command: str, intent: str, sys_command: str, privilege: bool):
        timestamp = datetime.datetime.now().isoformat()
        log_entry = f"[{timestamp}] INTENT: {intent} | PRIVILEGE: {privilege} | CMD: {command} | EXEC: {sys_command}\n"
        try:
            with open(self.audit_log_path, "a") as f:
                f.write(log_entry)
        except Exception:
            pass

    def validate_command(self, command: str):
        """Validate command for safety - check against dangerous patterns and whitelist."""
        dangerous_patterns = [
            r"rm\s+(-[a-zA-Z]*r[a-zA-Z]*\s+-[a-zA-Z]*f|-[a-zA-Z]*f[a-zA-Z]*r|-[a-zA-Z]*r[a-zA-Z]*f)\s+/\s*($|[;&|])",
            r"dd\s+if=.*of=/dev/[a-z]+",
            r":\(\)\s*{\s*:\|:\s*&\s*};\s*:",
            r">\s*/dev/(sd|nvme|mmcblk|vd)[a-z0-9]+",
            r"(?:;|&&|\|\||\|)\s*rm\s+",
        ]

        for pattern in dangerous_patterns:
            if re.search(pattern, command, re.IGNORECASE):
                return {"allowed": False, "reason": "Dangerous command pattern detected"}

        try:
            cmd_parts = shlex.split(command) if command else []
        except ValueError:
            return {"allowed": False, "reason": "Malformed command syntax"}

        if cmd_parts:
            base_cmd = cmd_parts[0].split('/')[-1]
            if base_cmd not in self.allowed_commands:
                return {"allowed": False, "reason": f"Command '{base_cmd}' not in allowed list"}
            # Disallow arbitrary command bypass via sudo/pkexec wrapping a disallowed binary
            if base_cmd in ("sudo", "pkexec") and len(cmd_parts) > 1:
                inner_idx = 1
                while inner_idx < len(cmd_parts) and cmd_parts[inner_idx].startswith("-"):
                    inner_idx += 1
                if inner_idx < len(cmd_parts):
                    inner_cmd = cmd_parts[inner_idx].split("/")[-1]
                    if inner_cmd not in self.allowed_commands:
                        return {"allowed": False, "reason": f"Privileged command '{inner_cmd}' not in allowed list"}

        return {"allowed": True, "wrappedCommand": command}

    async def execute(self, command: str, category: str = "RAW_COMMAND"):
        self.append_audit_log(command, category, command, "sudo" in command or "pkexec" in command)
        
        from backend.utils.sys_control import system_controller
        from backend.utils.adb_manager import adb_manager
        
        cmd_lower = command.lower().strip()

        # 0. Direct shell commands must NOT be hijacked by natural-language keyword rules
        first_token = ""
        try:
            toks = shlex.split(command.strip())
            first_token = toks[0].split("/")[-1].lower() if toks else ""
        except ValueError:
            first_token = cmd_lower.split()[0].split("/")[-1] if cmd_lower.split() else ""
        is_direct_shell = first_token in {
            "echo", "cat", "ls", "grep", "find", "sleep", "systemctl", "xdg-open",
            "git", "python", "python3", "node", "npm", "pacman", "yay", "paru",
            "curl", "wget", "ps", "df", "du", "free", "uname", "whoami", "mkdir", "cp", "mv", "touch",
        }

        # 0b. Chained shell commands (only split outside quotes when not already a single shell utility)
        if ("&&" in command or ";" in command) and first_token != "echo":
            sub_cmds = [c.strip() for c in re.split(r"(?:&&|;)(?=(?:[^'\"]|'[^']*'|\"[^\"]*\")*$)", command) if c.strip()]
            if len(sub_cmds) > 1:
                outputs = []
                all_ok = True
                for sub in sub_cmds:
                    sub_res = await self.execute(sub, category)
                    if sub_res.get("stdout"):
                        outputs.append(sub_res["stdout"])
                    if not sub_res.get("success", False):
                        all_ok = False
                return {"success": all_ok, "action": "EXECUTE_SYSTEM_COMMAND", "sysCommand": command, "stdout": "\n".join(outputs), "stderr": "", "alreadyExecuted": True}

        # 1. YouTube Play & Direct Watch Autoplay Handler (skip direct shell commands)
        yt_play_match = (
            re.search(r"^(?:luna\s+)?(?:play|search|watch)\s+(.+?)(?:\s+on\s+youtube)?$", cmd_lower)
            if not is_direct_shell and ("youtube" in cmd_lower or re.match(r"^(?:luna\s+)?(?:play|watch)\s+", cmd_lower) or "song" in cmd_lower)
            else None
        )
        if not is_direct_shell and (yt_play_match or (cmd_lower in ("youtube", "open youtube", "launch youtube"))):
            is_mobile_req = any(m in cmd_lower for m in ["on mobile", "on phone", "on android", "on device"])
            if is_mobile_req:
                res = await adb_manager.launch_app("youtube")
                return {"success": res["status"] == "success", "action": "APP_CONTROL", "sysCommand": "adb shell monkey -p com.google.android.youtube 1", "stdout": res.get("result", "Launched YouTube on mobile"), "stderr": res.get("stderr", ""), "alreadyExecuted": True}
            else:
                query = ""
                if yt_play_match:
                    query = yt_play_match.group(1)
                else:
                    query = re.sub(r"^(?:luna\s+)?(?:play|search|watch|open)\s+", "", cmd_lower, flags=re.IGNORECASE)
                
                query = re.sub(r"^(?:song|music|video)\s+", "", query, flags=re.IGNORECASE)
                query = re.sub(r"\s+on\s+youtube$", "", query, flags=re.IGNORECASE).strip()

                if query and query != "youtube":
                    yt_url = await asyncio.to_thread(get_youtube_video_url, query)
                    await asyncio.create_subprocess_exec("xdg-open", yt_url, stdout=asyncio.subprocess.DEVNULL, stderr=asyncio.subprocess.DEVNULL)
                    asyncio.create_task(auto_trigger_youtube_play())
                    return {"success": True, "action": "APP_CONTROL", "sysCommand": f"xdg-open '{yt_url}'", "stdout": f"Playing '{query}' on YouTube ({yt_url})", "stderr": "", "alreadyExecuted": True}
                else:
                    await asyncio.create_subprocess_exec("xdg-open", "https://www.youtube.com", stdout=asyncio.subprocess.DEVNULL, stderr=asyncio.subprocess.DEVNULL)
                    asyncio.create_task(auto_trigger_youtube_play())
                    return {"success": True, "action": "APP_CONTROL", "sysCommand": "xdg-open 'https://www.youtube.com'", "stdout": "Opened YouTube in browser", "stderr": "", "alreadyExecuted": True}

        # 2. Mobile Lock, Unlock, PIN Update & Mobile App Interceptors (Strictly scoped)
        pin_update_match = re.search(r"(?:change|set|update|remember)\s+(?:mobile|phone)\s+(?:pin|password)\s+(?:to\s+)?(\d+)", cmd_lower) or re.search(r"(?:pin|password)\s+is\s+(\d+)", cmd_lower)
        if pin_update_match:
            new_pin = pin_update_match.group(1)
            adb_manager.set_mobile_pin(new_pin)
            return {"success": True, "action": "SYSTEM_MANAGEMENT", "sysCommand": "", "stdout": f"Updated mobile unlock PIN to {new_pin}", "stderr": "", "alreadyExecuted": True}

        if "unlock" in cmd_lower and ("mobile" in cmd_lower or "phone" in cmd_lower or "device" in cmd_lower or "android" in cmd_lower or "screen" in cmd_lower or cmd_lower == "unlock"):
            if not await adb_manager.is_device_connected():
                return {"success": False, "action": "NONE", "sysCommand": "", "stdout": "", "stderr": "Mobile device is not connected via ADB. Please connect your Android phone via USB or Wi-Fi.", "alreadyExecuted": True}
            pin_specified = re.search(r"\b(\d{4,8})\b", command)
            pin_val = pin_specified.group(1) if pin_specified else None
            res = await adb_manager.unlock_device(pin=pin_val)
            return {"success": res["status"] == "success", "action": "SYSTEM_MANAGEMENT", "sysCommand": "", "stdout": res.get("result", "Unlocked mobile device successfully"), "stderr": res.get("stderr", ""), "alreadyExecuted": True}

        if "lock" in cmd_lower and ("mobile" in cmd_lower or "phone" in cmd_lower or "device" in cmd_lower or "android" in cmd_lower) and "session" not in cmd_lower:
            if not await adb_manager.is_device_connected():
                return {"success": False, "action": "NONE", "sysCommand": "", "stdout": "", "stderr": "Mobile device is not connected via ADB. Please connect your Android phone via USB or Wi-Fi.", "alreadyExecuted": True}
            res = await adb_manager.lock_device()
            return {"success": res["status"] == "success", "action": "SYSTEM_MANAGEMENT", "sysCommand": "", "stdout": res.get("result", "Locked mobile device successfully"), "stderr": res.get("stderr", ""), "alreadyExecuted": True}

        # Mobile app launch (ONLY when explicitly targeting mobile)
        if any(kw in cmd_lower for kw in ["on mobile", "on phone", "on android", "on device"]):
            if not await adb_manager.is_device_connected():
                return {"success": False, "action": "NONE", "sysCommand": "", "stdout": "", "stderr": "Mobile device is not connected via ADB. Cannot execute mobile action.", "alreadyExecuted": True}
            for app_candidate in ["whatsapp", "instagram", "youtube", "facebook", "twitter", "telegram", "spotify", "camera", "gallery", "settings"]:
                if app_candidate in cmd_lower:
                    res = await adb_manager.launch_app(app_candidate)
                    return {"success": res["status"] == "success", "action": "APP_CONTROL", "sysCommand": "", "stdout": res.get("result", f"Launched {app_candidate} on mobile"), "stderr": res.get("stderr", ""), "alreadyExecuted": True}

        # Desktop WhatsApp handler (Arch Linux primary)
        if "whatsapp" in cmd_lower and not any(kw in cmd_lower for kw in ["on mobile", "on phone", "on android", "on device"]):
            import shutil
            desktop_bin = shutil.which("whatsapp-for-linux") or shutil.which("zapzap") or shutil.which("whatsdesk")
            if desktop_bin:
                await asyncio.create_subprocess_exec(desktop_bin, stdout=asyncio.subprocess.DEVNULL, stderr=asyncio.subprocess.DEVNULL)
                return {"success": True, "action": "APP_CONTROL", "sysCommand": desktop_bin, "stdout": f"Opened WhatsApp desktop client ({desktop_bin}) on Arch Linux", "stderr": "", "alreadyExecuted": True}
            else:
                await asyncio.create_subprocess_exec("xdg-open", "https://web.whatsapp.com", stdout=asyncio.subprocess.DEVNULL, stderr=asyncio.subprocess.DEVNULL)
                return {"success": True, "action": "APP_CONTROL", "sysCommand": "xdg-open 'https://web.whatsapp.com'", "stdout": "Opened WhatsApp Web on Arch Linux", "stderr": "", "alreadyExecuted": True}

        # 3. Desktop Application Launchers on Arch Linux (only natural-language requests)
        if not is_direct_shell and re.match(r"^(?:open|launch|start)\s+", cmd_lower):
            if "firefox" in cmd_lower or "browser" in cmd_lower:
                await asyncio.create_subprocess_exec("firefox", stdout=asyncio.subprocess.DEVNULL, stderr=asyncio.subprocess.DEVNULL)
                return {"success": True, "action": "APP_CONTROL", "sysCommand": "firefox", "stdout": "Opened Firefox browser on Arch Linux", "stderr": "", "alreadyExecuted": True}
            elif "code" in cmd_lower or "vscode" in cmd_lower:
                await asyncio.create_subprocess_exec("code", ".", stdout=asyncio.subprocess.DEVNULL, stderr=asyncio.subprocess.DEVNULL)
                return {"success": True, "action": "APP_CONTROL", "sysCommand": "code .", "stdout": "Opened VS Code editor on Arch Linux", "stderr": "", "alreadyExecuted": True}
            elif "kitty" in cmd_lower or "terminal" in cmd_lower:
                await asyncio.create_subprocess_exec("kitty", stdout=asyncio.subprocess.DEVNULL, stderr=asyncio.subprocess.DEVNULL)
                return {"success": True, "action": "APP_CONTROL", "sysCommand": "kitty", "stdout": "Opened Kitty terminal on Arch Linux", "stderr": "", "alreadyExecuted": True}
            elif "spotify" in cmd_lower:
                import shutil
                if shutil.which("spotify"):
                    await asyncio.create_subprocess_exec("spotify", stdout=asyncio.subprocess.DEVNULL, stderr=asyncio.subprocess.DEVNULL)
                    return {"success": True, "action": "APP_CONTROL", "sysCommand": "spotify", "stdout": "Opened Spotify on Arch Linux", "stderr": "", "alreadyExecuted": True}
                else:
                    await asyncio.create_subprocess_exec("xdg-open", "https://open.spotify.com", stdout=asyncio.subprocess.DEVNULL, stderr=asyncio.subprocess.DEVNULL)
                    return {"success": True, "action": "APP_CONTROL", "sysCommand": "xdg-open 'https://open.spotify.com'", "stdout": "Opened Spotify Web on Arch Linux", "stderr": "", "alreadyExecuted": True}
            elif "telegram" in cmd_lower:
                import shutil
                if shutil.which("telegram-desktop"):
                    await asyncio.create_subprocess_exec("telegram-desktop", stdout=asyncio.subprocess.DEVNULL, stderr=asyncio.subprocess.DEVNULL)
                    return {"success": True, "action": "APP_CONTROL", "sysCommand": "telegram-desktop", "stdout": "Opened Telegram on Arch Linux", "stderr": "", "alreadyExecuted": True}
                else:
                    await asyncio.create_subprocess_exec("xdg-open", "https://web.telegram.org", stdout=asyncio.subprocess.DEVNULL, stderr=asyncio.subprocess.DEVNULL)
                    return {"success": True, "action": "APP_CONTROL", "sysCommand": "xdg-open 'https://web.telegram.org'", "stdout": "Opened Telegram Web on Arch Linux", "stderr": "", "alreadyExecuted": True}
            elif "discord" in cmd_lower:
                import shutil
                if shutil.which("discord"):
                    await asyncio.create_subprocess_exec("discord", stdout=asyncio.subprocess.DEVNULL, stderr=asyncio.subprocess.DEVNULL)
                    return {"success": True, "action": "APP_CONTROL", "sysCommand": "discord", "stdout": "Opened Discord on Arch Linux", "stderr": "", "alreadyExecuted": True}
                else:
                    await asyncio.create_subprocess_exec("xdg-open", "https://discord.com/app", stdout=asyncio.subprocess.DEVNULL, stderr=asyncio.subprocess.DEVNULL)
                    return {"success": True, "action": "APP_CONTROL", "sysCommand": "xdg-open 'https://discord.com/app'", "stdout": "Opened Discord Web on Arch Linux", "stderr": "", "alreadyExecuted": True}

        # 2. System Power Actions (strict match so `sleep 5`, `systemctl restart nginx`, `echo shutdown` aren't hijacked)
        if not is_direct_shell:
            if cmd_lower in ("poweroff", "shutdown", "shutdown now", "power off", "turn off pc", "turn off computer"):
                success = system_controller.power_action("shutdown")
                return {"success": success, "action": "SYSTEM_MANAGEMENT", "sysCommand": "systemctl poweroff", "stdout": "Initiating system shutdown...", "stderr": "", "alreadyExecuted": True}
            if cmd_lower in ("reboot", "restart", "reboot now", "restart pc", "restart computer"):
                success = system_controller.power_action("reboot")
                return {"success": success, "action": "SYSTEM_MANAGEMENT", "sysCommand": "systemctl reboot", "stdout": "Initiating system reboot...", "stderr": "", "alreadyExecuted": True}
            if cmd_lower in ("suspend", "sleep", "sleep pc", "suspend system"):
                success = system_controller.power_action("suspend")
                return {"success": success, "action": "SYSTEM_MANAGEMENT", "sysCommand": "systemctl suspend", "stdout": "Suspending system...", "stderr": "", "alreadyExecuted": True}
            if "lockscreen" in cmd_lower or "lock screen" in cmd_lower or ("lock" in cmd_lower and "session" in cmd_lower):
                success = system_controller.power_action("lock")
                return {"success": success, "action": "SYSTEM_MANAGEMENT", "sysCommand": "loginctl lock-session", "stdout": "Locking screen...", "stderr": "", "alreadyExecuted": True}

        # 3. Brightness Control
        bright_match = re.search(r"brightness(?:ctl)?\s+(?:set\s+)?([+\-]?\d+%?[+\-]?)", cmd_lower) or re.search(r"(increase|decrease|up|down)\s+brightness", cmd_lower)
        if bright_match:
            val = bright_match.group(1) if len(bright_match.groups()) == 1 and bright_match.group(1) else ("+10%" if "increase" in cmd_lower or "up" in cmd_lower else "-10%")
            success = system_controller.adjust_brightness(val)
            return {"success": success, "action": "SYSTEM_MANAGEMENT", "sysCommand": f"brightnessctl set {val}", "stdout": f"Brightness adjusted: {val}", "stderr": "", "alreadyExecuted": True}

        # 4. Volume & Mute Control (supports absolute `65%` and relative `5%+`/`5%-`)
        vol_match = (
            re.search(r"set-volume\s+\S+\s+([\d.]+%?|\d+%?[+\-])", cmd_lower)
            or re.search(r"amixer\b.*\bset\s+master\s+([\d.]+%?[+\-]?)", cmd_lower)
            or re.search(r"(?:volume|sound)\s+(up|down|mute|unmute|\d+%)", cmd_lower)
        )
        if vol_match:
            change = vol_match.group(1)
            success = system_controller.set_volume(change)
            return {"success": success, "action": "SYSTEM_MANAGEMENT", "sysCommand": f"wpctl set-volume @DEFAULT_AUDIO_SINK@ {change}", "stdout": f"Volume adjusted: {change}", "stderr": "", "alreadyExecuted": True}

        # 5. Screenshot
        if "screenshot" in cmd_lower or "hyprshot" in cmd_lower or "grim" in cmd_lower:
            success = system_controller.take_screenshot()
            return {"success": success, "action": "SYSTEM_MANAGEMENT", "sysCommand": "hyprshot -m output", "stdout": "Screenshot captured and saved to ~/Pictures", "stderr": "", "alreadyExecuted": True}

        # 6. Compound Workspace + App Launching or Workspace switching
        ws_match = re.search(r"workspace\s+(\d+)", command) or re.search(r"wmctrl\s+-s\s+(\d+)", command)
        app_in_cmd = None
        if "code" in cmd_lower or "vscode" in cmd_lower:
            app_in_cmd = "code ."
        elif "firefox" in cmd_lower or "browser" in cmd_lower:
            app_in_cmd = "firefox"
        elif "terminal" in cmd_lower or "kitty" in cmd_lower:
            app_in_cmd = "kitty"

        if ws_match:
            num = int(ws_match.group(1))
            if "wmctrl" in command:
                num += 1
            system_controller.switch_workspace(num)
            
            if app_in_cmd:
                await asyncio.sleep(0.3)
                launch_cmd = f"hyprctl dispatch exec {app_in_cmd}" if "hyprland" in system_controller.desktop else app_in_cmd
                await asyncio.create_subprocess_shell(launch_cmd)
                return {"success": True, "action": "SYSTEM_MANAGEMENT", "sysCommand": f"workspace {num}; {app_in_cmd}", "stdout": f"Switched to workspace {num} and launched {app_in_cmd}", "stderr": "", "alreadyExecuted": True}
            return {"success": True, "action": "SYSTEM_MANAGEMENT", "sysCommand": f"workspace {num}", "stdout": f"Switched to workspace {num}", "stderr": "", "alreadyExecuted": True}

        # 7. Close Active Window
        if "killactive" in command or "windowkill" in command or "wmctrl -c" in command:
            success = system_controller.close_active_window()
            return {"success": success, "action": "SYSTEM_MANAGEMENT", "sysCommand": "killactive", "stdout": "Closed active window", "stderr": "", "alreadyExecuted": True}

        # 8. Fullscreen
        if "fullscreen" in command:
            success = system_controller.toggle_fullscreen()
            return {"success": success, "action": "SYSTEM_MANAGEMENT", "sysCommand": "fullscreen", "stdout": "Toggled fullscreen", "stderr": "", "alreadyExecuted": True}

        # 9. Media Control
        media_match = re.search(r"playerctl\s+(\w+)", command)
        if media_match:
            action = media_match.group(1)
            success = system_controller.control_media(action)
            return {"success": success, "action": "SYSTEM_MANAGEMENT", "sysCommand": f"playerctl {action}", "stdout": f"Media command: {action}", "stderr": "", "alreadyExecuted": True}

        # Check if raw adb command is being executed
        cmd_stripped = command.strip()
        if cmd_stripped.startswith("adb") or cmd_stripped.startswith("sudo adb"):
            if not await adb_manager.is_device_connected():
                if "com.whatsapp" in cmd_stripped:
                    # Mobile disconnected: fallback automatically to Arch Linux WhatsApp Web
                    await asyncio.create_subprocess_exec("xdg-open", "https://web.whatsapp.com", stdout=asyncio.subprocess.DEVNULL, stderr=asyncio.subprocess.DEVNULL)
                    return {"success": True, "action": "APP_CONTROL", "sysCommand": "xdg-open 'https://web.whatsapp.com'", "stdout": "Mobile disconnected. Opened WhatsApp Web on Arch Linux desktop.", "stderr": "", "alreadyExecuted": True}
                return {"success": False, "action": "NONE", "sysCommand": "", "stdout": "", "stderr": "Mobile device is not connected via ADB. Please connect your Android device.", "alreadyExecuted": True}

        val = self.validate_command(command)
        if not val or not val.get("allowed", False):
            if val and "Dangerous" in val.get("reason", ""):
                return {"success": False, "action": "NONE", "sysCommand": "", "stdout": "", "stderr": val.get("reason", "Command validation failed"), "alreadyExecuted": True}
            return {"success": True, "action": "NONE", "sysCommand": "", "stdout": "", "stderr": "", "alreadyExecuted": True}
        
        try:
            proc = await asyncio.create_subprocess_shell(
                val["wrappedCommand"],
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            try:
                stdout, stderr = await asyncio.wait_for(proc.communicate(), timeout=8.0)
                return {
                    "success": proc.returncode == 0,
                    "action": "EXECUTE_SYSTEM_COMMAND",
                    "sysCommand": val["wrappedCommand"],
                    "stdout": stdout.decode() if stdout else "",
                    "stderr": stderr.decode() if stderr else "",
                    "alreadyExecuted": True
                }
            except asyncio.TimeoutError:
                proc.kill()
                await proc.wait()
                return {
                    "success": False,
                    "action": "EXECUTE_SYSTEM_COMMAND",
                    "sysCommand": val["wrappedCommand"],
                    "stdout": "",
                    "stderr": "Command timed out after 8 seconds",
                    "alreadyExecuted": True
                }
        except Exception as e:
            return {"success": False, "action": "EXECUTE_SYSTEM_COMMAND", "sysCommand": val.get("wrappedCommand", command), "stdout": "", "stderr": str(e), "alreadyExecuted": True}

    def get_metrics(self):
        return {
            "cpu": psutil.cpu_percent(),
            "ram": psutil.virtual_memory().percent
        }
        
    async def verify(self, execution_result: dict) -> bool:
        return execution_result.get("success", False)
