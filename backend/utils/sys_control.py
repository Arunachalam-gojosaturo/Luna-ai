import os
import re
import subprocess
import shutil
import time

class SystemController:
    """
    Abstractions for Arch Linux, Hyprland, Wayland, and audio/display/power controls.
    """
    def __init__(self):
        self.desktop = os.getenv("XDG_CURRENT_DESKTOP", "").lower()
        self.session_type = os.getenv("XDG_SESSION_TYPE", "").lower()
        print(f"[SystemController] Detected Desktop: {self.desktop}, Session Type: {self.session_type}")

    def execute_cmd(self, cmd: list) -> bool:
        """Executes a command and returns True if successful."""
        try:
            subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            return True
        except Exception as e:
            print(f"[SystemController] Command {cmd} failed: {e}")
            return False

    def switch_workspace(self, workspace_num: int) -> bool:
        """Switches to a specific workspace (1-indexed)."""
        if workspace_num < 1:
            return False
        if "hyprland" in self.desktop:
            return self.execute_cmd(["hyprctl", "dispatch", "workspace", str(workspace_num)])

        if "kde" in self.desktop and shutil.which("qdbus"):
            return self.execute_cmd(["qdbus", "org.kde.KWin", "/KWin", "org.kde.KWin.setCurrentDesktop", str(workspace_num)])

        if "gnome" in self.desktop:
            gdbus_cmd = [
                "gdbus", "call", "--session",
                "--dest", "org.gnome.Shell",
                "--object-path", "/org/gnome/Shell",
                "--method", "org.gnome.Shell.Eval",
                f"global.workspace_manager.get_workspace_by_index({workspace_num - 1}).activate(global.get_current_time());"
            ]
            if self.execute_cmd(gdbus_cmd):
                return True

        if shutil.which("hyprctl"):
            return self.execute_cmd(["hyprctl", "dispatch", "workspace", str(workspace_num)])
        if shutil.which("qdbus"):
            return self.execute_cmd(["qdbus", "org.kde.KWin", "/KWin", "org.kde.KWin.setCurrentDesktop", str(workspace_num)])
        if shutil.which("wmctrl"):
            return self.execute_cmd(["wmctrl", "-s", str(workspace_num - 1)])

        if self.session_type == "x11" and shutil.which("xdotool"):
            return self.execute_cmd(["xdotool", "key", f"super+{workspace_num}"])
        elif shutil.which("wtype"):
            return self.execute_cmd(["wtype", "-M", "super", "-k", str(workspace_num)])

        return False

    def close_active_window(self) -> bool:
        """Closes the currently active window."""
        if "hyprland" in self.desktop or (not self.desktop and shutil.which("hyprctl")):
            return self.execute_cmd(["hyprctl", "dispatch", "killactive"])

        if shutil.which("xdotool") and self.session_type == "x11":
            return self.execute_cmd(["xdotool", "windowkill", "active"])

        if shutil.which("wmctrl"):
            return self.execute_cmd(["wmctrl", "-c", ":ACTIVE:"])

        return False

    def toggle_fullscreen(self) -> bool:
        """Toggles fullscreen on active window."""
        if "hyprland" in self.desktop or (not self.desktop and shutil.which("hyprctl")):
            return self.execute_cmd(["hyprctl", "dispatch", "fullscreen"])

        if shutil.which("xdotool") and self.session_type == "x11":
            return self.execute_cmd(["xdotool", "key", "F11"])

        if shutil.which("wmctrl"):
            return self.execute_cmd(["wmctrl", "-r", ":ACTIVE:", "-b", "toggle,fullscreen"])

        return False

    def set_volume(self, change: str) -> bool:
        """
        Adjusts or sets system volume.
        change can be relative ("5%+", "5%-", "+10%", "-10%", "up", "down"),
        absolute ("65%", "0.65"), or "mute"/"toggle_mute".
        """
        raw = str(change).strip().lower()
        if raw in ["mute", "toggle_mute"]:
            return self.toggle_mute()

        is_relative = ("+" in raw) or ("-" in raw) or raw in ("up", "down")
        direction = "+" if ("+" in raw or raw == "up") else "-"

        num_match = re.search(r"(\d+(?:\.\d+)?)", raw)
        if num_match:
            val_num = float(num_match.group(1))
            if not is_relative and "%" not in raw and val_num <= 1.5:
                pct = max(0, min(150, int(round(val_num * 100))))
            else:
                pct = max(0, min(150, int(round(val_num))))
        else:
            pct = 5

        # 1. WirePlumber wpctl (standard on modern Arch/Hyprland)
        if shutil.which("wpctl"):
            if is_relative:
                arg = f"{pct / 100.0:.2f}{direction}"
            else:
                arg = f"{pct / 100.0:.2f}"
            return self.execute_cmd(["wpctl", "set-volume", "@DEFAULT_AUDIO_SINK@", arg])

        # 2. PulseAudio pactl
        if shutil.which("pactl"):
            arg = f"{direction}{pct}%" if is_relative else f"{pct}%"
            return self.execute_cmd(["pactl", "set-sink-volume", "@DEFAULT_SINK@", arg])

        # 3. ALSA amixer fallback
        if shutil.which("amixer"):
            arg = f"{pct}%{direction}" if is_relative else f"{pct}%"
            return self.execute_cmd(["amixer", "set", "Master", arg])

        return False

    def toggle_mute(self) -> bool:
        """Toggles audio mute."""
        if shutil.which("wpctl"):
            return self.execute_cmd(["wpctl", "set-mute", "@DEFAULT_AUDIO_SINK@", "toggle"])
        if shutil.which("pactl"):
            return self.execute_cmd(["pactl", "set-sink-mute", "@DEFAULT_SINK@", "toggle"])
        if shutil.which("amixer"):
            return self.execute_cmd(["amixer", "set", "Master", "toggle"])
        return False

    def adjust_brightness(self, change: str) -> bool:
        """
        Adjusts or sets display brightness.
        change can be relative ("+10%", "-10%", "10%+", "10%-", "up", "down")
        or absolute ("50%").
        """
        raw = str(change).strip().lower()
        is_relative = ("+" in raw) or ("-" in raw) or raw in ("up", "down")
        direction = "+" if ("+" in raw or raw == "up") else "-"

        num_match = re.search(r"(\d+)", raw)
        pct_num = max(1, min(100, int(num_match.group(1)))) if num_match else 10

        if shutil.which("brightnessctl"):
            arg = f"{pct_num}%{direction}" if is_relative else f"{pct_num}%"
            return self.execute_cmd(["brightnessctl", "set", arg])
        if shutil.which("light"):
            if is_relative:
                flag = "-A" if direction == "+" else "-U"
                return self.execute_cmd(["light", flag, str(pct_num)])
            return self.execute_cmd(["light", "-S", str(pct_num)])
        return False

    def power_action(self, action: str) -> bool:
        """Handles Linux system power management (shutdown, reboot, suspend, lock)."""
        action = action.lower().strip()
        if action in ["shutdown", "poweroff"]:
            return self.execute_cmd(["systemctl", "poweroff"])
        elif action in ["reboot", "restart"]:
            return self.execute_cmd(["systemctl", "reboot"])
        elif action in ["suspend", "sleep"]:
            return self.execute_cmd(["systemctl", "suspend"])
        elif action in ["lock", "lockscreen"]:
            try:
                if shutil.which("hyprlock"):
                    subprocess.Popen(["hyprlock"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
                    return True
                elif shutil.which("swaylock"):
                    subprocess.Popen(["swaylock"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
                    return True
                else:
                    return self.execute_cmd(["loginctl", "lock-session"])
            except Exception as e:
                print(f"[SystemController] Lock failed: {e}")
                return False
        return False

    def take_screenshot(self) -> bool:
        """Takes a full screen screenshot and saves to ~/Pictures."""
        pictures_dir = os.path.expanduser("~/Pictures")
        os.makedirs(pictures_dir, exist_ok=True)
        filename = f"{pictures_dir}/screenshot_{int(time.time())}.png"

        if shutil.which("hyprshot"):
            return self.execute_cmd(["hyprshot", "-m", "output", "-o", pictures_dir, "-f", os.path.basename(filename)])
        if shutil.which("grim"):
            return self.execute_cmd(["grim", filename])
        if shutil.which("maim"):
            return self.execute_cmd(["maim", filename])
        return False

    def control_media(self, action: str) -> bool:
        """
        Controls media playback.
        action can be "play", "pause", "play-pause", "next", "previous", "stop"
        """
        if shutil.which("playerctl"):
            return self.execute_cmd(["playerctl", action])
        return False

# Singleton instance
system_controller = SystemController()
