#!/usr/bin/env bash
# ==============================================================================
#  Luna-Ai installer
#  Advanced Multi-Linux Installer for Luna AI (Autonomous AI Operating System)
#  Supports: Arch Linux family, Ubuntu/Debian family, Fedora/RHEL, openSUSE, Alpine
#
#  One-Line Installation:
#    curl -sSL https://raw.githubusercontent.com/Arunachalam-gojosaturo/Luna-ai/main/install.sh | bash
#
#  Local Usage:
#    ./install.sh [OPTIONS]    (run ./install.sh --help for all flags)
# ==============================================================================

set -Eeuo pipefail

# ------------------------------------------------------------------------------
# Identity & Default Configuration
# ------------------------------------------------------------------------------
INSTALLER_NAME="Luna-Ai installer"
DEFAULT_VERSION="2.2.0"
REPO_URL="https://github.com/Arunachalam-gojosaturo/Luna-ai.git"

XDG_DATA_HOME_RESOLVED="${XDG_DATA_HOME:-$HOME/.local/share}"
XDG_CONFIG_HOME_RESOLVED="${XDG_CONFIG_HOME:-$HOME/.config}"
XDG_CACHE_HOME_RESOLVED="${XDG_CACHE_HOME:-$HOME/.cache}"

DEFAULT_INSTALL_DIR="$XDG_DATA_HOME_RESOLVED/luna-ai"
BIN_DIR="$HOME/.local/bin"
DESKTOP_DIR="$XDG_DATA_HOME_RESOLVED/applications"
ICON_DIR="$XDG_DATA_HOME_RESOLVED/icons/hicolor/256x256/apps"
SYSTEMD_USER_DIR="$XDG_CONFIG_HOME_RESOLVED/systemd/user"
MODEL_DIR="${KOKORO_MODELS_DIR:-$XDG_DATA_HOME_RESOLVED/luna-ai/models}"
LOG_DIR="$XDG_CACHE_HOME_RESOLVED/luna-ai"
TIMESTAMP="$(date +%Y%m%d-%H%M%S)"
LOG_FILE="$LOG_DIR/installer-$TIMESTAMP.log"

KOKORO_MODEL_URL="https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/kokoro-v1.0.onnx"
KOKORO_VOICES_URL="https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/voices-v1.0.bin"

# ------------------------------------------------------------------------------
# Runtime Options
# ------------------------------------------------------------------------------
AUTO_YES=0
DRY_RUN=0
VERBOSE=0
NO_COLOR=0
SKIP_SYSTEM_DEPS=0
SKIP_MODELS=0
SKIP_WHATSAPP=0
SKIP_BUILD=0
WITH_SERVICE=0
DO_UNINSTALL=0
PURGE=0
CUSTOM_INSTALL_DIR=""
DISTRO_OVERRIDE=""

# Tracking state for summary & error diagnostics
CURRENT_STEP_NUM=0
TOTAL_STEPS=8
CURRENT_STEP_TITLE="Initialization"
START_EPOCH="$(date +%s)"
WARNINGS=()
FAILURES=()
PKG_MANAGER="none"
PKG_LIST=()
TARGET_DIR=""
APP_VERSION="$DEFAULT_VERSION"
SUDO=""
SOURCE_MODE="local"
SOURCE_DIR=""
NET_OK=0
DISTRO="unknown"
DISTRO_NAME="Unknown Linux"
DISTRO_LIKE=""
KERNEL_VER=""
ARCH=""
DESKTOP_ENV=""
SESSION_TYPE=""
CPU_CORES="?"
RAM_TOTAL="?"
RAM_AVAIL="?"
DISK_AVAIL="?"
DISK_AVAIL_MB=0

# ------------------------------------------------------------------------------
# CLI Argument Parsing
# ------------------------------------------------------------------------------
show_help() {
    cat <<EOF
${INSTALLER_NAME} (v${DEFAULT_VERSION})
Advanced Universal Multi-Linux Installer for Luna AI

Usage:
  ./install.sh [OPTIONS]

Options:
  -y, --yes               Non-interactive mode (accept defaults automatically)
      --dry-run           Inspect system and display full install plan without making changes
      --install-dir DIR   Install/update Luna AI into DIR (default: ~/.local/share/luna-ai)
      --distro ID         Override detected distro ID (arch, ubuntu, debian, fedora, opensuse, alpine)
      --skip-system-deps  Skip OS package manager dependency installation
      --skip-models       Skip Kokoro-ONNX offline voice model download (~350 MB)
      --skip-whatsapp     Skip WhatsApp Node.js bridge dependency install
      --skip-build        Skip frontend production build (npm run build)
      --with-service      Install systemd user service (luna-ai.service)
      --uninstall         Remove Luna AI launchers, desktop entry, icon, and service
      --purge             Used with --uninstall: also remove downloaded models and logs
  -v, --verbose           Stream full subprocess output live to terminal
      --no-color          Disable ANSI colors and box formatting
  -h, --help              Show this help message and exit

Examples:
  ./install.sh
  ./install.sh --dry-run
  ./install.sh --yes --skip-models
  ./install.sh --install-dir ~/Apps/luna-ai --with-service
  ./install.sh --uninstall
EOF
}

while [[ $# -gt 0 ]]; do
    case "$1" in
        -y|--yes)             AUTO_YES=1 ;;
        --dry-run)            DRY_RUN=1 ;;
        --verbose|-v)         VERBOSE=1 ;;
        --no-color)           NO_COLOR=1 ;;
        --skip-system-deps)   SKIP_SYSTEM_DEPS=1 ;;
        --skip-models)        SKIP_MODELS=1 ;;
        --skip-whatsapp)      SKIP_WHATSAPP=1 ;;
        --skip-build)         SKIP_BUILD=1 ;;
        --with-service)       WITH_SERVICE=1 ;;
        --uninstall)          DO_UNINSTALL=1 ;;
        --purge)              PURGE=1 ;;
        --distro)
            [[ $# -lt 2 ]] && { echo "Error: --distro requires a value" >&2; exit 2; }
            DISTRO_OVERRIDE="$2"; shift ;;
        --install-dir)
            [[ $# -lt 2 ]] && { echo "Error: --install-dir requires a path" >&2; exit 2; }
            CUSTOM_INSTALL_DIR="$2"; shift ;;
        -h|--help)
            show_help; exit 0 ;;
        *)
            echo "Error: Unknown option '$1'. Run './install.sh --help' for usage." >&2
            exit 2 ;;
    esac
    shift
done

# ------------------------------------------------------------------------------
# Terminal Styling & Logging Helpers
# ------------------------------------------------------------------------------
if [[ "$NO_COLOR" -eq 0 ]] && [[ -t 1 ]] && [[ "${TERM:-}" != "dumb" ]]; then
    C_RESET=$'\033[0m'
    C_BOLD=$'\033[1m'
    C_DIM=$'\033[2m'
    C_CYAN=$'\033[38;5;51m'
    C_BLUE=$'\033[38;5;39m'
    C_GREEN=$'\033[38;5;84m'
    C_YELLOW=$'\033[38;5;221m'
    C_RED=$'\033[38;5;203m'
    C_MAGENTA=$'\033[38;5;177m'
    C_WHITE=$'\033[97m'
else
    C_RESET=""; C_BOLD=""; C_DIM=""; C_CYAN=""; C_BLUE=""
    C_GREEN=""; C_YELLOW=""; C_RED=""; C_MAGENTA=""; C_WHITE=""
fi

RULE_WIDE="━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
RULE_THIN="────────────────────────────────────────────────────────────────────────"

strip_ansi() {
    sed -E $'s/\x1b\\[[0-9;]*m//g'
}

init_log() {
    if [[ "$DRY_RUN" -eq 1 ]]; then
        LOG_FILE="/dev/null"
        return 0
    fi
    mkdir -p "$LOG_DIR" 2>/dev/null || true
    touch "$LOG_FILE" 2>/dev/null || LOG_FILE="/tmp/luna-ai-installer-$TIMESTAMP.log"
    {
        echo "========================================================================"
        echo "  $INSTALLER_NAME — Installation Log"
        echo "  Started: $(date -Is)"
        echo "  User: $(id -un) | UID: $EUID | Host: $(hostname 2>/dev/null || echo unknown)"
        echo "========================================================================"
    } >> "$LOG_FILE" 2>/dev/null || true
}

log_file_only() {
    [[ "$DRY_RUN" -eq 1 ]] && return 0
    printf '[%s] %s\n' "$(date +%H:%M:%S)" "$*" >> "$LOG_FILE" 2>/dev/null || true
}

has_cmd() {
    command -v "$1" >/dev/null 2>&1
}

format_duration() {
    local secs="$1"
    if (( secs >= 60 )); then
        printf "%dm %02ds" $((secs / 60)) $((secs % 60))
    else
        printf "%ds" "$secs"
    fi
}

badge_ok()   { printf "%s[  OK  ]%s" "${C_GREEN}${C_BOLD}" "${C_RESET}"; }
badge_skip() { printf "%s[ SKIP ]%s" "${C_BLUE}${C_BOLD}" "${C_RESET}"; }
badge_warn() { printf "%s[ WARN ]%s" "${C_YELLOW}${C_BOLD}" "${C_RESET}"; }
badge_fail() { printf "%s[ FAIL ]%s" "${C_RED}${C_BOLD}" "${C_RESET}"; }
badge_plan() { printf "%s[ PLAN ]%s" "${C_CYAN}${C_BOLD}" "${C_RESET}"; }
badge_info() { printf "%s[ INFO ]%s" "${C_MAGENTA}${C_BOLD}" "${C_RESET}"; }

info()    { printf "  %s %s\n" "$(badge_info)" "$*"; log_file_only "[INFO] $*"; }
ok()      { printf "  %s %s\n" "$(badge_ok)" "$*"; log_file_only "[OK] $*"; }
skip()    { printf "  %s %s\n" "$(badge_skip)" "$*"; log_file_only "[SKIP] $*"; }
warn()    { printf "  %s %s\n" "$(badge_warn)" "$*"; WARNINGS+=("$*"); log_file_only "[WARN] $*"; }
failmsg() { printf "  %s %s\n" "$(badge_fail)" "$*"; FAILURES+=("$*"); log_file_only "[FAIL] $*"; }
detail()  { printf "           %s%s%s\n" "${C_DIM}" "$*" "${C_RESET}"; log_file_only "  $*"; }

kv_row() {
    local key="$1"
    local val="$2"
    printf "  %s%-22s%s %s\n" "${C_CYAN}" "$key" "${C_RESET}" "$val"
}

draw_progress_bar() {
    local current="$1"
    local total="$2"
    local width=30
    local pct=0
    local filled=0
    if (( total > 0 )); then
        pct=$(( current * 100 / total ))
        filled=$(( current * width / total ))
    fi
    local empty=$(( width - filled ))
    local bar_fill=""
    local bar_empty=""
    local i
    for ((i = 0; i < filled; i++)); do bar_fill+="█"; done
    for ((i = 0; i < empty; i++)); do bar_empty+="░"; done
    printf "%s[%s%s%s%s%s]%s %s%3d%%%s" \
        "${C_DIM}" "${C_CYAN}" "$bar_fill" "${C_DIM}" "$bar_empty" "${C_DIM}" "${C_RESET}" \
        "${C_BOLD}" "$pct" "${C_RESET}"
}

step_header() {
    CURRENT_STEP_NUM=$((CURRENT_STEP_NUM + 1))
    CURRENT_STEP_TITLE="$1"
    local subtitle="${2:-}"
    printf "\n%s%s%s\n" "${C_BLUE}${C_BOLD}" "$RULE_THIN" "${C_RESET}"
    printf "  %sStep %d/%d%s  %s%s%s   " \
        "${C_MAGENTA}${C_BOLD}" "$CURRENT_STEP_NUM" "$TOTAL_STEPS" "${C_RESET}" \
        "${C_WHITE}${C_BOLD}" "$CURRENT_STEP_TITLE" "${C_RESET}"
    draw_progress_bar "$((CURRENT_STEP_NUM - 1))" "$TOTAL_STEPS"
    printf "\n"
    if [[ -n "$subtitle" ]]; then
        printf "  %s%s%s\n" "${C_DIM}" "$subtitle" "${C_RESET}"
    fi
    log_file_only "=== STEP $CURRENT_STEP_NUM/$TOTAL_STEPS: $CURRENT_STEP_TITLE ==="
}

step_done() {
    local elapsed="$1"
    printf "  %s Step %d/%d finished in %s  " \
        "$(badge_ok)" "$CURRENT_STEP_NUM" "$TOTAL_STEPS" "$(format_duration "$elapsed")"
    draw_progress_bar "$CURRENT_STEP_NUM" "$TOTAL_STEPS"
    printf "\n"
}

run_cmd() {
    local label="$1"
    shift
    log_file_only "CMD: $*"

    if [[ "$DRY_RUN" -eq 1 ]]; then
        printf "  %s %s\n" "$(badge_plan)" "$label"
        detail "$*"
        return 0
    fi

    local t0 t1
    t0="$(date +%s)"
    if [[ "$VERBOSE" -eq 1 ]]; then
        info "$label"
        detail "$*"
        "$@" 2>&1 | tee -a "$LOG_FILE"
        local rc=${PIPESTATUS[0]}
        t1="$(date +%s)"
        return "$rc"
    else
        info "$label"
        if "$@" >> "$LOG_FILE" 2>&1; then
            t1="$(date +%s)"
            ok "$label ($(format_duration $((t1 - t0))))"
            return 0
        else
            local rc=$?
            t1="$(date +%s)"
            failmsg "$label failed with exit code $rc ($(format_duration $((t1 - t0))))"
            return "$rc"
        fi
    fi
}

on_error() {
    local rc=$?
    local line_no="${1:-?}"
    local bad_cmd="${2:-unknown}"
    printf "\n%s%s%s\n" "${C_RED}${C_BOLD}" "$RULE_WIDE" "${C_RESET}" >&2
    printf "  %s %s interrupted during Step %d/%d (%s)\n" \
        "$(badge_fail)" "$INSTALLER_NAME" "$CURRENT_STEP_NUM" "$TOTAL_STEPS" "$CURRENT_STEP_TITLE" >&2
    printf "  %sLine:%s %s   %sExit code:%s %s\n" "${C_BOLD}" "${C_RESET}" "$line_no" "${C_BOLD}" "${C_RESET}" "$rc" >&2
    printf "  %sCommand:%s %s\n" "${C_BOLD}" "${C_RESET}" "$bad_cmd" >&2
    if [[ "$DRY_RUN" -eq 0 ]] && [[ -f "$LOG_FILE" ]]; then
        printf "  %sLog file:%s %s\n" "${C_BOLD}" "${C_RESET}" "$LOG_FILE" >&2
        printf "\n  %sLast 12 log lines:%s\n" "${C_DIM}" "${C_RESET}" >&2
        tail -n 12 "$LOG_FILE" 2>/dev/null | sed 's/^/    /' >&2 || true
    fi
    printf "%s%s%s\n" "${C_RED}${C_BOLD}" "$RULE_WIDE" "${C_RESET}" >&2
    exit "$rc"
}
trap 'on_error "$LINENO" "$BASH_COMMAND"' ERR

print_banner() {
    local mode_label="Standard Install"
    if [[ "$DO_UNINSTALL" -eq 1 ]]; then
        mode_label="Uninstall"
    elif [[ "$DRY_RUN" -eq 1 ]]; then
        mode_label="Dry Run (Preview Only — No Changes)"
    elif [[ "$VERBOSE" -eq 1 ]]; then
        mode_label="Verbose Install"
    fi

    printf "\n%s%s%s\n" "${C_CYAN}${C_BOLD}" "$RULE_WIDE" "${C_RESET}"
    printf "%s  ╔════════════════════════════════════════════════════════════════════╗%s\n" "${C_CYAN}${C_BOLD}" "${C_RESET}"
    printf "%s  ║%s   %s🌙  %-29s%s %sv%-28s%s  %s║%s\n" \
        "${C_CYAN}${C_BOLD}" "${C_RESET}" "${C_WHITE}${C_BOLD}" "$INSTALLER_NAME" "${C_RESET}" \
        "${C_MAGENTA}" "$APP_VERSION" "${C_RESET}" "${C_CYAN}${C_BOLD}" "${C_RESET}"
    printf "%s  ║%s   %s%-62s%s   %s║%s\n" \
        "${C_CYAN}${C_BOLD}" "${C_RESET}" "${C_DIM}" "Autonomous Personal AI Operating System — Multi-Linux Setup" "${C_RESET}" \
        "${C_CYAN}${C_BOLD}" "${C_RESET}"
    printf "%s  ╚════════════════════════════════════════════════════════════════════╝%s\n" "${C_CYAN}${C_BOLD}" "${C_RESET}"
    kv_row "Installer:" "$INSTALLER_NAME"
    kv_row "Mode:" "$mode_label"
    kv_row "Started:" "$(date '+%Y-%m-%d %H:%M:%S %Z')"
    if [[ "$DRY_RUN" -eq 0 ]]; then
        kv_row "Install Log:" "$LOG_FILE"
    fi
    printf "%s%s%s\n" "${C_CYAN}${C_BOLD}" "$RULE_WIDE" "${C_RESET}"
}

# ------------------------------------------------------------------------------
# System Detection & Inspection
# ------------------------------------------------------------------------------
detect_version_from_source() {
    local src="$1"
    if [[ -f "$src/package.json" ]] && has_cmd python3; then
        local ver
        ver=$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1])).get("version",""))' "$src/package.json" 2>/dev/null || true)
        if [[ -n "$ver" ]]; then
            APP_VERSION="$ver"
        fi
    fi
}

detect_source_location() {
    local script_dir=""
    if [[ -n "${BASH_SOURCE[0]:-}" ]] && [[ -f "${BASH_SOURCE[0]}" ]]; then
        script_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
    fi
    local cwd
    cwd="$(pwd)"

    if [[ -n "$script_dir" ]] && [[ -f "$script_dir/luna_desktop.py" ]] && [[ -f "$script_dir/package.json" ]]; then
        SOURCE_MODE="local"
        SOURCE_DIR="$script_dir"
    elif [[ -f "$cwd/luna_desktop.py" ]] && [[ -f "$cwd/package.json" ]]; then
        SOURCE_MODE="local"
        SOURCE_DIR="$cwd"
    else
        SOURCE_MODE="remote"
        SOURCE_DIR="$DEFAULT_INSTALL_DIR"
    fi

    if [[ -n "$CUSTOM_INSTALL_DIR" ]]; then
        TARGET_DIR="$CUSTOM_INSTALL_DIR"
    elif [[ "$SOURCE_MODE" == "local" ]]; then
        TARGET_DIR="$SOURCE_DIR"
    else
        TARGET_DIR="$DEFAULT_INSTALL_DIR"
    fi

    if [[ "$SOURCE_MODE" == "local" ]]; then
        detect_version_from_source "$SOURCE_DIR"
    fi
}

detect_system() {
    if [[ -f /etc/os-release ]]; then
        # shellcheck disable=SC1091
        . /etc/os-release
        DISTRO="${ID:-unknown}"
        DISTRO_NAME="${PRETTY_NAME:-${NAME:-$DISTRO}}"
        DISTRO_LIKE="${ID_LIKE:-}"
    fi
    if [[ -n "$DISTRO_OVERRIDE" ]]; then
        DISTRO="$DISTRO_OVERRIDE"
        DISTRO_NAME="$DISTRO_OVERRIDE (override)"
    fi

    KERNEL_VER="$(uname -r 2>/dev/null || echo unknown)"
    ARCH="$(uname -m 2>/dev/null || echo unknown)"
    DESKTOP_ENV="${XDG_CURRENT_DESKTOP:-${DESKTOP_SESSION:-Headless / Unknown}}"
    SESSION_TYPE="${XDG_SESSION_TYPE:-tty}"

    if has_cmd nproc; then
        CPU_CORES="$(nproc)"
    fi

    if [[ -r /proc/meminfo ]]; then
        local total_kb avail_kb
        total_kb="$(awk '/^MemTotal:/ {print $2}' /proc/meminfo)"
        avail_kb="$(awk '/^MemAvailable:/ {print $2}' /proc/meminfo)"
        if [[ -n "$total_kb" ]]; then
            RAM_TOTAL="$(awk -v k="$total_kb" 'BEGIN {printf "%.1f GB", k/1048576}')"
        fi
        if [[ -n "$avail_kb" ]]; then
            RAM_AVAIL="$(awk -v k="$avail_kb" 'BEGIN {printf "%.1f GB", k/1048576}')"
        fi
    fi

    local check_path="$TARGET_DIR"
    while [[ ! -d "$check_path" ]] && [[ "$check_path" != "/" ]]; do
        check_path="$(dirname "$check_path")"
    done
    if has_cmd df; then
        local df_kb
        df_kb="$(df -Pk "$check_path" 2>/dev/null | awk 'NR==2 {print $4}')"
        if [[ -n "$df_kb" ]]; then
            DISK_AVAIL_MB=$((df_kb / 1024))
            DISK_AVAIL="$(awk -v k="$df_kb" 'BEGIN {printf "%.1f GB", k/1048576}')"
        fi
    fi

    if [[ "$EUID" -ne 0 ]] && has_cmd sudo; then
        SUDO="sudo"
    else
        SUDO=""
    fi

    # Resolve package manager and accurate per-distro packages
    local match="$DISTRO $DISTRO_LIKE"
    case "$match" in
        *arch*|*manjaro*|*artix*|*endeavouros*|*garuda*|*cachyos*)
            PKG_MANAGER="pacman"
            PKG_LIST=(
                nodejs npm python python-pip mpv polkit qt6-webengine
                python-pyqt6 python-pyqt6-webengine git curl wl-clipboard
                jq libnotify espeak-ng libsndfile python-soundfile
                libpulse alsa-utils portaudio ffmpeg
            )
            ;;
        *ubuntu*|*debian*|*pop*|*mint*|*elementary*|*zorin*)
            PKG_MANAGER="apt"
            PKG_LIST=(
                nodejs npm python3 python3-pip python3-venv mpv polkitd pkexec
                git curl python3-pyqt6 python3-pyqt6.qtwebengine wl-clipboard
                jq libnotify-bin espeak-ng libsndfile1 portaudio19-dev ffmpeg
            )
            ;;
        *fedora*|*rhel*|*centos*|*rocky*|*almalinux*)
            PKG_MANAGER="dnf"
            PKG_LIST=(
                nodejs npm python3 python3-pip mpv polkit git curl
                python3-pyqt6 python3-pyqt6-webengine wl-clipboard jq
                libnotify espeak-ng libsndfile portaudio-devel ffmpeg-free
            )
            ;;
        *opensuse*|*suse*)
            PKG_MANAGER="zypper"
            PKG_LIST=(
                nodejs npm python3 python3-pip mpv polkit git curl
                python3-PyQt6 python3-PyQt6-WebEngine wl-clipboard jq
                libnotify-tools espeak-ng libsndfile1 libsndfile-devel
                portaudio-devel ffmpeg
            )
            ;;
        *alpine*)
            PKG_MANAGER="apk"
            PKG_LIST=(
                nodejs npm python3 py3-pip mpv polkit git curl jq
                build-base gcc musl-dev python3-dev espeak-ng
                libsndfile-dev portaudio-dev wl-clipboard libnotify
                py3-pyqt6 ffmpeg
            )
            ;;
        *)
            PKG_MANAGER="unknown"
            PKG_LIST=()
            ;;
    esac

    # Quick non-blocking connectivity check
    if has_cmd curl && curl -sI --max-time 3 https://github.com >/dev/null 2>&1; then
        NET_OK=1
    elif has_cmd ping && ping -c 1 -W 2 1.1.1.1 >/dev/null 2>&1; then
        NET_OK=1
    else
        NET_OK=0
    fi
}

tool_version() {
    local bin="$1"
    shift || true
    if has_cmd "$bin"; then
        local out
        out="$("$bin" "$@" 2>&1 | head -n 1 || true)"
        printf "%s%s%s" "${C_GREEN}" "${out:-installed}" "${C_RESET}"
    else
        printf "%smissing%s" "${C_YELLOW}" "${C_RESET}"
    fi
}

print_system_report() {
    printf "\n  %sSYSTEM & ENVIRONMENT INSPECTION%s\n" "${C_WHITE}${C_BOLD}" "${C_RESET}"
    printf "  %s%s%s\n" "${C_DIM}" "────────────────────────────────────────────────────────────────────" "${C_RESET}"
    kv_row "Operating System:" "$DISTRO_NAME ($DISTRO)"
    kv_row "Kernel / Arch:" "$KERNEL_VER ($ARCH)"
    kv_row "Desktop / Session:" "$DESKTOP_ENV / $SESSION_TYPE"
    kv_row "Shell:" "${SHELL:-unknown}"
    kv_row "CPU / RAM:" "${CPU_CORES} cores | ${RAM_AVAIL} available / ${RAM_TOTAL} total"
    kv_row "Disk Free (target):" "${DISK_AVAIL}"
    kv_row "Package Manager:" "$PKG_MANAGER (${SUDO:-no sudo/root})"
    if [[ "$NET_OK" -eq 1 ]]; then
        kv_row "Network Status:" "${C_GREEN}Online (GitHub reachable)${C_RESET}"
    else
        kv_row "Network Status:" "${C_YELLOW}Offline or restricted${C_RESET}"
    fi
    kv_row "Python 3:" "$(tool_version python3 --version)"
    kv_row "Node.js:" "$(tool_version node --version)"
    kv_row "npm:" "$(tool_version npm --version)"
    kv_row "Git:" "$(tool_version git --version)"
    kv_row "curl / jq / ffmpeg:" "$(has_cmd curl && echo "${C_GREEN}curl${C_RESET}" || echo "${C_YELLOW}no curl${C_RESET}") / $(has_cmd jq && echo "${C_GREEN}jq${C_RESET}" || echo "${C_YELLOW}no jq${C_RESET}") / $(has_cmd ffmpeg && echo "${C_GREEN}ffmpeg${C_RESET}" || echo "${C_YELLOW}no ffmpeg${C_RESET}")"
    kv_row "Wayland tools:" "$(has_cmd wl-copy && echo "${C_GREEN}wl-clipboard${C_RESET}" || echo "${C_YELLOW}no wl-clipboard${C_RESET}") / $(has_cmd hyprctl && echo "${C_GREEN}hyprctl${C_RESET}" || echo "${C_DIM}no hyprctl${C_RESET}") / $(has_cmd notify-send && echo "${C_GREEN}notify-send${C_RESET}" || echo "${C_YELLOW}no notify-send${C_RESET}")"
    kv_row "Android / Audio:" "$(has_cmd adb && echo "${C_GREEN}adb${C_RESET}" || echo "${C_DIM}no adb${C_RESET}") / $(has_cmd scrcpy && echo "${C_GREEN}scrcpy${C_RESET}" || echo "${C_DIM}no scrcpy${C_RESET}") / $(has_cmd mpv && echo "${C_GREEN}mpv${C_RESET}" || echo "${C_YELLOW}no mpv${C_RESET}")"
}

print_install_plan() {
    printf "\n  %sINSTALLATION PLAN & DESTINATIONS%s\n" "${C_WHITE}${C_BOLD}" "${C_RESET}"
    printf "  %s%s%s\n" "${C_DIM}" "────────────────────────────────────────────────────────────────────" "${C_RESET}"
    kv_row "Source Mode:" "$SOURCE_MODE$([[ "$SOURCE_MODE" == "remote" ]] && echo " ($REPO_URL)" || echo " (existing checkout)")"
    kv_row "Install Directory:" "$TARGET_DIR"
    kv_row "Python Virtualenv:" "$TARGET_DIR/venv (with --system-site-packages)"
    kv_row "CLI Launchers:" "$BIN_DIR/{luna-ai, luna, luna-cli, luna-hypr}"
    kv_row "Desktop Entry:" "$DESKTOP_DIR/Luna-AI.desktop"
    kv_row "Desktop Icon:" "$ICON_DIR/luna-ai.png"
    kv_row "Voice Models Dir:" "$MODEL_DIR"
    if [[ "$WITH_SERVICE" -eq 1 ]]; then
        kv_row "Systemd User Unit:" "$SYSTEMD_USER_DIR/luna-ai.service"
    fi
    kv_row "System Packages:" "$([[ "$SKIP_SYSTEM_DEPS" -eq 1 ]] && echo "Skipped (--skip-system-deps)" || echo "${#PKG_LIST[@]} packages via $PKG_MANAGER")"
    kv_row "Offline TTS Models:" "$([[ "$SKIP_MODELS" -eq 1 ]] && echo "Skipped (--skip-models)" || echo "Kokoro-ONNX v1.0 (~350 MB total)")"
    kv_row "WhatsApp Bridge:" "$([[ "$SKIP_WHATSAPP" -eq 1 ]] && echo "Skipped (--skip-whatsapp)" || echo "Install npm packages if package.json present")"
    kv_row "Frontend Build:" "$([[ "$SKIP_BUILD" -eq 1 ]] && echo "Skipped (--skip-build)" || echo "npm install + npm run build")"

    if [[ "$DISK_AVAIL_MB" -gt 0 ]] && [[ "$DISK_AVAIL_MB" -lt 1500 ]] && [[ "$SKIP_MODELS" -eq 0 ]]; then
        warn "Low disk space detected (${DISK_AVAIL}). At least 1.5 GB recommended with Kokoro models."
    fi

    if [[ "$AUTO_YES" -eq 0 ]] && [[ "$DRY_RUN" -eq 0 ]] && [[ -t 0 ]]; then
        printf "\n"
        read -r -p "  Proceed with ${INSTALLER_NAME}? [Y/n] " reply || reply="n"
        case "${reply:-y}" in
            [Yy]|[Yy][Ee][Ss]) ;;
            *)
                printf "\n  Installation cancelled by user. No changes were made.\n\n"
                exit 0
                ;;
        esac
    fi
}

# ------------------------------------------------------------------------------
# Uninstall Flow
# ------------------------------------------------------------------------------
run_uninstall() {
    TOTAL_STEPS=4
    step_header "Removing Luna AI launchers" "Deleting CLI wrappers in $BIN_DIR"
    local f
    for f in "$BIN_DIR/luna-ai" "$BIN_DIR/luna" "$BIN_DIR/luna-cli" "$BIN_DIR/luna-hypr"; do
        if [[ -e "$f" || -L "$f" ]]; then
            if [[ "$DRY_RUN" -eq 1 ]]; then
                printf "  %s Would remove %s\n" "$(badge_plan)" "$f"
            else
                rm -f "$f"
                ok "Removed $f"
            fi
        else
            skip "Not found: $f"
        fi
    done

    step_header "Removing desktop integration" "Cleaning desktop entry and icon"
    for f in "$DESKTOP_DIR/Luna-AI.desktop" "$ICON_DIR/luna-ai.png"; do
        if [[ -e "$f" ]]; then
            if [[ "$DRY_RUN" -eq 1 ]]; then
                printf "  %s Would remove %s\n" "$(badge_plan)" "$f"
            else
                rm -f "$f"
                ok "Removed $f"
            fi
        else
            skip "Not found: $f"
        fi
    done
    if [[ "$DRY_RUN" -eq 0 ]] && has_cmd update-desktop-database; then
        update-desktop-database "$DESKTOP_DIR" >/dev/null 2>&1 || true
    fi

    step_header "Removing systemd user service" "Stopping and disabling luna-ai.service if present"
    local svc="$SYSTEMD_USER_DIR/luna-ai.service"
    if [[ -f "$svc" ]]; then
        if [[ "$DRY_RUN" -eq 1 ]]; then
            printf "  %s Would disable & remove %s\n" "$(badge_plan)" "$svc"
        else
            if has_cmd systemctl; then
                systemctl --user disable --now luna-ai.service >/dev/null 2>&1 || true
            fi
            rm -f "$svc"
            ok "Removed $svc"
        fi
    else
        skip "No systemd user unit found"
    fi

    step_header "Cleanup summary" "Optional purge of voice models and installer logs"
    if [[ "$PURGE" -eq 1 ]]; then
        for d in "$MODEL_DIR" "$LOG_DIR"; do
            if [[ -d "$d" ]]; then
                if [[ "$DRY_RUN" -eq 1 ]]; then
                    printf "  %s Would remove directory %s\n" "$(badge_plan)" "$d"
                else
                    rm -rf "$d"
                    ok "Purged $d"
                fi
            fi
        done
    else
        info "Preserved voice models ($MODEL_DIR) and project files. Use --purge to delete models/logs."
    fi

    printf "\n%s%s%s\n" "${C_GREEN}${C_BOLD}" "$RULE_WIDE" "${C_RESET}"
    printf "  %s %s — Uninstall complete.\n" "$(badge_ok)" "$INSTALLER_NAME"
    printf "%s%s%s\n\n" "${C_GREEN}${C_BOLD}" "$RULE_WIDE" "${C_RESET}"
}

# ------------------------------------------------------------------------------
# Install Steps
# ------------------------------------------------------------------------------
step_system_deps() {
    local t0; t0="$(date +%s)"
    step_header "System dependencies" "Installing required OS packages via $PKG_MANAGER"

    if [[ "$SKIP_SYSTEM_DEPS" -eq 1 ]]; then
        skip "Skipped OS package installation (--skip-system-deps)"
        step_done $(( $(date +%s) - t0 ))
        return 0
    fi

    if [[ "$PKG_MANAGER" == "unknown" ]] || [[ "${#PKG_LIST[@]}" -eq 0 ]]; then
        warn "Unsupported distro '$DISTRO'. Skipping OS package install — ensure Python 3, Node.js, npm, git, curl, PyQt6, mpv, libsndfile, and ffmpeg are installed."
        step_done $(( $(date +%s) - t0 ))
        return 0
    fi

    info "Target packages (${#PKG_LIST[@]}):"
    detail "${PKG_LIST[*]}"

    local -a prefix=()
    [[ -n "$SUDO" ]] && prefix=("$SUDO")

    case "$PKG_MANAGER" in
        pacman)
            run_cmd "Installing Arch Linux packages via pacman" "${prefix[@]}" pacman -S --needed --noconfirm "${PKG_LIST[@]}" \
                || warn "Some Arch packages failed to install — inspect $LOG_FILE"
            ;;
        apt)
            run_cmd "Refreshing apt package index" "${prefix[@]}" apt-get update -qq || true
            run_cmd "Installing Debian/Ubuntu packages via apt" "${prefix[@]}" apt-get install -y "${PKG_LIST[@]}" \
                || warn "Some apt packages failed to install — inspect $LOG_FILE"
            ;;
        dnf)
            run_cmd "Installing Fedora/RHEL packages via dnf" "${prefix[@]}" dnf install -y "${PKG_LIST[@]}" \
                || warn "Some dnf packages failed to install — inspect $LOG_FILE"
            ;;
        zypper)
            run_cmd "Installing openSUSE packages via zypper" "${prefix[@]}" zypper install -y "${PKG_LIST[@]}" \
                || warn "Some zypper packages failed to install — inspect $LOG_FILE"
            ;;
        apk)
            run_cmd "Installing Alpine packages via apk" "${prefix[@]}" apk add "${PKG_LIST[@]}" \
                || warn "Some Alpine packages failed to install — inspect $LOG_FILE"
            ;;
    esac

    # Optional user group membership (audio / adbusers / plugdev)
    local cur_user
    cur_user="$(id -un)"
    if [[ "$DRY_RUN" -eq 0 ]]; then
        if getent group audio >/dev/null 2>&1 && ! id -nG "$cur_user" | grep -qw audio; then
            "${prefix[@]}" usermod -aG audio "$cur_user" >/dev/null 2>&1 && ok "Added $cur_user to 'audio' group" || true
        fi
        local grp
        for grp in adbusers plugdev; do
            if getent group "$grp" >/dev/null 2>&1 && ! id -nG "$cur_user" | grep -qw "$grp"; then
                "${prefix[@]}" usermod -aG "$grp" "$cur_user" >/dev/null 2>&1 && ok "Added $cur_user to '$grp' group" || true
            fi
        done
    else
        detail "Would add user '$cur_user' to audio/adbusers/plugdev groups if present."
    fi

    step_done $(( $(date +%s) - t0 ))
}

step_prepare_source() {
    local t0; t0="$(date +%s)"
    step_header "Luna AI source repository" "Preparing application source at $TARGET_DIR"

    if [[ "$SOURCE_MODE" == "local" ]] && [[ "$TARGET_DIR" == "$SOURCE_DIR" ]]; then
        ok "Using local repository: $TARGET_DIR (v$APP_VERSION)"
        step_done $(( $(date +%s) - t0 ))
        return 0
    fi

    if [[ "$SOURCE_MODE" == "local" ]] && [[ "$TARGET_DIR" != "$SOURCE_DIR" ]]; then
        run_cmd "Copying local repository to $TARGET_DIR" bash -c "mkdir -p \"$TARGET_DIR\" && cp -a \"$SOURCE_DIR/.\" \"$TARGET_DIR/\""
    elif [[ -d "$TARGET_DIR/.git" ]]; then
        run_cmd "Updating existing Luna AI repository" git -C "$TARGET_DIR" pull --ff-only origin main
    else
        run_cmd "Cloning Luna AI repository ($REPO_URL)" git clone --depth 1 "$REPO_URL" "$TARGET_DIR"
    fi

    if [[ "$DRY_RUN" -eq 0 ]]; then
        detect_version_from_source "$TARGET_DIR"
    fi
    step_done $(( $(date +%s) - t0 ))
}

step_python_env() {
    local t0; t0="$(date +%s)"
    step_header "Python virtual environment & packages" "Creating venv (--system-site-packages) and installing requirements"

    if ! has_cmd python3; then
        failmsg "python3 is required but not installed."
        exit 1
    fi

    local py_ver
    py_ver="$(python3 -c 'import sys; print(f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}")')"
    info "Detected Python: $py_ver"

    local venv_dir="$TARGET_DIR/venv"
    if [[ ! -d "$venv_dir" ]]; then
        run_cmd "Creating Python virtual environment at $venv_dir" python3 -m venv --system-site-packages "$venv_dir"
    else
        ok "Existing virtual environment found at $venv_dir"
    fi

    run_cmd "Upgrading pip, setuptools, and wheel inside venv" "$venv_dir/bin/python" -m pip install --upgrade pip setuptools wheel

    if [[ -f "$TARGET_DIR/requirements.txt" ]]; then
        local req_count
        req_count="$(grep -cvE '^[[:space:]]*(#|$)' "$TARGET_DIR/requirements.txt" || echo 0)"
        info "Installing $req_count requirement entries from requirements.txt..."
        run_cmd "Installing Python dependencies (requirements.txt)" "$venv_dir/bin/pip" install -r "$TARGET_DIR/requirements.txt" \
            || warn "Some Python packages failed to install — check $LOG_FILE (e.g., optional native deps like pyaudio)."
    else
        warn "requirements.txt not found in $TARGET_DIR"
    fi

    if [[ "$DRY_RUN" -eq 0 ]]; then
        # Verify core GUI & offline voice imports; attempt install if missing
        if ! "$venv_dir/bin/python" -c "import PyQt6, PyQt6.QtWebEngineWidgets" >/dev/null 2>&1; then
            run_cmd "Installing PyQt6 & PyQt6-WebEngine" "$venv_dir/bin/pip" install PyQt6 PyQt6-WebEngine \
                || warn "PyQt6-WebEngine unavailable; desktop launcher will fall back to Firefox."
        else
            ok "PyQt6 & QtWebEngine verified"
        fi

        local pkg_count
        pkg_count="$("$venv_dir/bin/pip" list --format=freeze 2>/dev/null | wc -l | tr -d ' ')"
        ok "Python environment ready ($pkg_count packages visible in venv)"

        local mod ver
        for mod in fastapi uvicorn pydantic httpx groq edge_tts kokoro_onnx soundfile; do
            ver="$("$venv_dir/bin/python" -c "import importlib, importlib.metadata as m; importlib.import_module('$mod'); print(m.version('${mod//_/-}'))" 2>/dev/null || true)"
            if [[ -n "$ver" ]]; then
                detail "  ✓ ${mod}: ${ver}"
            else
                detail "  • ${mod}: not installed / optional"
            fi
        done
    fi

    step_done $(( $(date +%s) - t0 ))
}

download_model_file() {
    local url="$1"
    local dest="$2"
    local label="$3"
    local expected_hint="$4"

    if [[ -f "$dest" ]] && [[ -s "$dest" ]]; then
        local sz
        sz="$(du -h "$dest" 2>/dev/null | cut -f1)"
        ok "$label already installed ($sz) at $dest"
        return 0
    fi

    if ! has_cmd curl; then
        warn "curl not available — cannot download $label"
        return 0
    fi

    if [[ "$DRY_RUN" -eq 1 ]]; then
        printf "  %s Would download %s (%s) -> %s\n" "$(badge_plan)" "$label" "$expected_hint" "$dest"
        return 0
    fi

    info "Downloading $label ($expected_hint)..."
    detail "Source: $url"
    detail "Target: $dest"
    mkdir -p "$(dirname "$dest")"
    local tmp_dest="${dest}.part"
    if curl -fL -C - --retry 3 --retry-delay 2 --progress-bar "$url" -o "$tmp_dest"; then
        mv "$tmp_dest" "$dest"
        local sz
        sz="$(du -h "$dest" 2>/dev/null | cut -f1)"
        ok "Downloaded $label ($sz)"
    else
        rm -f "$tmp_dest"
        warn "Could not download $label. Edge-TTS online fallback will still work."
    fi
}

step_voice_models() {
    local t0; t0="$(date +%s)"
    step_header "Kokoro-ONNX offline neural TTS models" "Provisioning local speech synthesis models in $MODEL_DIR"

    if [[ "$SKIP_MODELS" -eq 1 ]]; then
        skip "Skipped offline voice model download (--skip-models)"
        step_done $(( $(date +%s) - t0 ))
        return 0
    fi

    if [[ "$DRY_RUN" -eq 0 ]]; then
        mkdir -p "$MODEL_DIR" "$TARGET_DIR/models"
    fi

    # Reuse existing repo-local models if already present
    if [[ -f "$TARGET_DIR/models/kokoro-v1.0.onnx" ]] && [[ ! -f "$MODEL_DIR/kokoro-v1.0.onnx" ]] && [[ "$DRY_RUN" -eq 0 ]]; then
        ln -sf "$TARGET_DIR/models/kokoro-v1.0.onnx" "$MODEL_DIR/kokoro-v1.0.onnx"
    fi
    if [[ -f "$TARGET_DIR/models/voices-v1.0.bin" ]] && [[ ! -f "$MODEL_DIR/voices-v1.0.bin" ]] && [[ "$DRY_RUN" -eq 0 ]]; then
        ln -sf "$TARGET_DIR/models/voices-v1.0.bin" "$MODEL_DIR/voices-v1.0.bin"
    fi

    download_model_file "$KOKORO_MODEL_URL" "$MODEL_DIR/kokoro-v1.0.onnx" "Kokoro-ONNX v1.0 model" "~325 MB"
    download_model_file "$KOKORO_VOICES_URL" "$MODEL_DIR/voices-v1.0.bin" "Kokoro voice bank" "~28 MB"

    step_done $(( $(date +%s) - t0 ))
}

step_frontend_build() {
    local t0; t0="$(date +%s)"
    step_header "Node.js dependencies & production UI build" "Installing npm packages and building React/Vite bundle"

    if [[ "$SKIP_BUILD" -eq 1 ]]; then
        skip "Skipped frontend install/build (--skip-build)"
        step_done $(( $(date +%s) - t0 ))
        return 0
    fi

    if ! has_cmd npm; then
        warn "npm not found — skipping frontend build. Install Node.js & npm and run 'npm install && npm run build'."
        step_done $(( $(date +%s) - t0 ))
        return 0
    fi

    if [[ -f "$TARGET_DIR/package-lock.json" ]]; then
        run_cmd "Installing Node.js dependencies (npm ci)" bash -c "cd \"$TARGET_DIR\" && npm ci --no-audit --no-fund" \
            || run_cmd "Fallback: installing Node.js dependencies (npm install)" bash -c "cd \"$TARGET_DIR\" && npm install --no-audit --no-fund"
    else
        run_cmd "Installing Node.js dependencies (npm install)" bash -c "cd \"$TARGET_DIR\" && npm install --no-audit --no-fund"
    fi

    run_cmd "Building production frontend (npm run build)" bash -c "cd \"$TARGET_DIR\" && npm run build"

    if [[ "$DRY_RUN" -eq 0 ]] && [[ -d "$TARGET_DIR/dist" ]]; then
        local dist_size
        dist_size="$(du -sh "$TARGET_DIR/dist" 2>/dev/null | cut -f1)"
        ok "Production bundle built at $TARGET_DIR/dist ($dist_size)"
    fi

    # Optional WhatsApp Node.js bridge dependencies
    local wa_dir="$TARGET_DIR/backend/agents/whatsapp_agent"
    if [[ "$SKIP_WHATSAPP" -eq 1 ]]; then
        skip "Skipped WhatsApp bridge dependencies (--skip-whatsapp)"
    elif [[ -f "$wa_dir/package.json" ]]; then
        run_cmd "Installing WhatsApp bridge dependencies" bash -c "cd \"$wa_dir\" && npm install --no-audit --no-fund" \
            || warn "WhatsApp bridge npm install failed (optional feature)."
    fi

    step_done $(( $(date +%s) - t0 ))
}

step_launchers_and_desktop() {
    local t0; t0="$(date +%s)"
    step_header "Launchers, desktop entry & config" "Creating system wrappers, icon, .env, and optional systemd unit"

    if [[ "$DRY_RUN" -eq 1 ]]; then
        printf "  %s Would create %s/{luna-ai,luna,luna-cli,luna-hypr}\n" "$(badge_plan)" "$BIN_DIR"
        printf "  %s Would install %s/Luna-AI.desktop\n" "$(badge_plan)" "$DESKTOP_DIR"
        printf "  %s Would install %s/luna-ai.png\n" "$(badge_plan)" "$ICON_DIR"
        if [[ "$WITH_SERVICE" -eq 1 ]]; then
            printf "  %s Would install %s/luna-ai.service\n" "$(badge_plan)" "$SYSTEMD_USER_DIR"
        fi
        step_done $(( $(date +%s) - t0 ))
        return 0
    fi

    mkdir -p "$BIN_DIR" "$DESKTOP_DIR" "$ICON_DIR"
    chmod +x "$TARGET_DIR/scripts/luna_hypr_ai.sh" 2>/dev/null || true

    # Primary GUI launcher
    cat > "$BIN_DIR/luna-ai" <<EOF
#!/usr/bin/env bash
cd "$TARGET_DIR"
if [[ -x "$TARGET_DIR/venv/bin/python" ]]; then
    exec "$TARGET_DIR/venv/bin/python" "$TARGET_DIR/luna_desktop.py" "\$@"
fi
exec python3 "$TARGET_DIR/luna_desktop.py" "\$@"
EOF
    chmod 755 "$BIN_DIR/luna-ai"
    ok "Installed launcher: $BIN_DIR/luna-ai"

    # Short alias
    cat > "$BIN_DIR/luna" <<EOF
#!/usr/bin/env bash
exec "$BIN_DIR/luna-ai" "\$@"
EOF
    chmod 755 "$BIN_DIR/luna"
    ok "Installed launcher: $BIN_DIR/luna"

    # CLI launcher
    cat > "$BIN_DIR/luna-cli" <<EOF
#!/usr/bin/env bash
cd "$TARGET_DIR"
if [[ -x "$TARGET_DIR/venv/bin/python" ]]; then
    exec "$TARGET_DIR/venv/bin/python" "$TARGET_DIR/luna_cli_enhanced.py" "\$@"
fi
exec python3 "$TARGET_DIR/luna_cli_enhanced.py" "\$@"
EOF
    chmod 755 "$BIN_DIR/luna-cli"
    ok "Installed launcher: $BIN_DIR/luna-cli"

    # Hyprland quick-action launcher
    cat > "$BIN_DIR/luna-hypr" <<EOF
#!/usr/bin/env bash
exec "$TARGET_DIR/scripts/luna_hypr_ai.sh" "\$@"
EOF
    chmod 755 "$BIN_DIR/luna-hypr"
    ok "Installed launcher: $BIN_DIR/luna-hypr"

    # Icon installation
    local icon_src=""
    if [[ -f "$TARGET_DIR/public/deskopticon.png" ]]; then
        icon_src="$TARGET_DIR/public/deskopticon.png"
    elif [[ -f "$TARGET_DIR/assets/deskopticon.png" ]]; then
        icon_src="$TARGET_DIR/assets/deskopticon.png"
    fi
    local desktop_icon="luna-ai"
    if [[ -n "$icon_src" ]]; then
        cp "$icon_src" "$ICON_DIR/luna-ai.png"
        desktop_icon="$ICON_DIR/luna-ai.png"
        ok "Installed icon: $ICON_DIR/luna-ai.png"
    fi

    # Freedesktop application entry
    cat > "$DESKTOP_DIR/Luna-AI.desktop" <<EOF
[Desktop Entry]
Name=Luna AI
Comment=Autonomous Personal AI Operating System & Daily Companion
Exec=$BIN_DIR/luna-ai
Icon=$desktop_icon
Terminal=false
Type=Application
Categories=Utility;Development;System;
Keywords=AI;Assistant;OperatingSystem;Hyprland;Luna;
EOF
    chmod 644 "$DESKTOP_DIR/Luna-AI.desktop"
    ok "Installed desktop entry: $DESKTOP_DIR/Luna-AI.desktop"

    if has_cmd update-desktop-database; then
        update-desktop-database "$DESKTOP_DIR" >/dev/null 2>&1 || true
    fi

    # Seed .env without overwriting existing secrets
    if [[ ! -f "$TARGET_DIR/.env" ]] && [[ -f "$TARGET_DIR/.env.example" ]]; then
        cp "$TARGET_DIR/.env.example" "$TARGET_DIR/.env"
        chmod 600 "$TARGET_DIR/.env"
        ok "Created config template: $TARGET_DIR/.env (mode 600)"
    elif [[ -f "$TARGET_DIR/.env" ]]; then
        ok "Preserved existing configuration: $TARGET_DIR/.env"
    fi

    # Optional systemd user service
    if [[ "$WITH_SERVICE" -eq 1 ]]; then
        mkdir -p "$SYSTEMD_USER_DIR"
        cat > "$SYSTEMD_USER_DIR/luna-ai.service" <<EOF
[Unit]
Description=Luna AI Backend Service
After=network-online.target
Wants=network-online.target

[Service]
Type=simple
WorkingDirectory=$TARGET_DIR
EnvironmentFile=-$TARGET_DIR/.env
ExecStart=$TARGET_DIR/venv/bin/python -m uvicorn backend.main:app --host 127.0.0.1 --port 3000
Restart=on-failure
RestartSec=5s
StandardOutput=journal
StandardError=journal

[Install]
WantedBy=default.target
EOF
        if has_cmd systemctl; then
            systemctl --user daemon-reload >/dev/null 2>&1 || true
        fi
        ok "Installed systemd user service: $SYSTEMD_USER_DIR/luna-ai.service"
        detail "Enable with: systemctl --user enable --now luna-ai.service"
    fi

    step_done $(( $(date +%s) - t0 ))
}

step_verify() {
    local t0; t0="$(date +%s)"
    step_header "Post-install verification" "Checking launchers, backend imports, UI bundle, and desktop entry"

    if [[ "$DRY_RUN" -eq 1 ]]; then
        skip "Dry-run mode — skipping post-install file verification"
        step_done $(( $(date +%s) - t0 ))
        return 0
    fi

    local bin
    for bin in luna-ai luna luna-cli luna-hypr; do
        if [[ -x "$BIN_DIR/$bin" ]]; then
            ok "Launcher executable: $BIN_DIR/$bin"
        else
            failmsg "Missing or non-executable launcher: $BIN_DIR/$bin"
        fi
    done

    if [[ -f "$TARGET_DIR/dist/index.html" ]]; then
        ok "Frontend bundle verified: $TARGET_DIR/dist/index.html"
    elif [[ "$SKIP_BUILD" -eq 1 ]]; then
        skip "Frontend bundle check skipped (--skip-build)"
    else
        warn "Frontend dist/index.html missing — UI will fall back to Vite dev server."
    fi

    if [[ -x "$TARGET_DIR/venv/bin/python" ]]; then
        if (cd "$TARGET_DIR" && "$TARGET_DIR/venv/bin/python" -c "import backend.main" >> "$LOG_FILE" 2>&1); then
            ok "Backend import check passed (backend.main)"
        else
            warn "Backend import check reported errors — review $LOG_FILE"
        fi
    fi

    if has_cmd desktop-file-validate && [[ -f "$DESKTOP_DIR/Luna-AI.desktop" ]]; then
        if desktop-file-validate "$DESKTOP_DIR/Luna-AI.desktop" >> "$LOG_FILE" 2>&1; then
            ok "Desktop entry validated (desktop-file-validate)"
        else
            warn "Desktop entry validation warnings — check $LOG_FILE"
        fi
    fi

    if [[ "$SKIP_MODELS" -eq 0 ]]; then
        if [[ -f "$MODEL_DIR/kokoro-v1.0.onnx" ]] && [[ -f "$MODEL_DIR/voices-v1.0.bin" ]]; then
            ok "Kokoro-ONNX offline TTS models present"
        else
            warn "Kokoro-ONNX models incomplete (Edge-TTS online fallback available)"
        fi
    fi

    step_done $(( $(date +%s) - t0 ))
}

print_final_summary() {
    local total_elapsed=$(( $(date +%s) - START_EPOCH ))
    local path_ok=1
    if [[ ":$PATH:" != *":$BIN_DIR:"* ]]; then
        path_ok=0
    fi

    printf "\n%s%s%s\n" "${C_GREEN}${C_BOLD}" "$RULE_WIDE" "${C_RESET}"
    if [[ "$DRY_RUN" -eq 1 ]]; then
        printf "  %s %s — Dry run finished cleanly in %s (no changes made)\n" \
            "$(badge_ok)" "${C_BOLD}${INSTALLER_NAME}${C_RESET}" "$(format_duration "$total_elapsed")"
    elif [[ "${#FAILURES[@]}" -gt 0 ]]; then
        printf "  %s %s completed with %d error(s) and %d warning(s) in %s\n" \
            "$(badge_warn)" "${C_BOLD}${INSTALLER_NAME}${C_RESET}" "${#FAILURES[@]}" "${#WARNINGS[@]}" "$(format_duration "$total_elapsed")"
    else
        printf "  %s %s — Luna AI v%s installed successfully in %s!\n" \
            "$(badge_ok)" "${C_BOLD}${INSTALLER_NAME}${C_RESET}" "$APP_VERSION" "$(format_duration "$total_elapsed")"
    fi
    printf "%s%s%s\n\n" "${C_GREEN}${C_BOLD}" "$RULE_WIDE" "${C_RESET}"

    printf "  %sINSTALLATION DETAILS%s\n" "${C_WHITE}${C_BOLD}" "${C_RESET}"
    printf "  %s%s%s\n" "${C_DIM}" "────────────────────────────────────────────────────────────────────" "${C_RESET}"
    kv_row "Installer:" "$INSTALLER_NAME"
    kv_row "Luna AI Version:" "v$APP_VERSION"
    kv_row "Install Directory:" "$TARGET_DIR"
    kv_row "Launchers:" "$BIN_DIR/{luna-ai, luna, luna-cli, luna-hypr}"
    kv_row "Desktop Entry:" "$DESKTOP_DIR/Luna-AI.desktop"
    kv_row "Config File:" "$TARGET_DIR/.env"
    kv_row "Models Directory:" "$MODEL_DIR"
    if [[ "$DRY_RUN" -eq 0 ]]; then
        kv_row "Full Install Log:" "$LOG_FILE"
    fi
    kv_row "Warnings / Errors:" "${#WARNINGS[@]} warning(s), ${#FAILURES[@]} error(s)"

    if [[ "$path_ok" -eq 0 ]]; then
        printf "\n  %s PATH notice: '%s' is not in your current PATH.\n" "$(badge_warn)" "$BIN_DIR"
        detail "Add to ~/.bashrc or ~/.zshrc:  export PATH=\"\$HOME/.local/bin:\$PATH\""
    fi

    printf "\n  %sHOW TO LAUNCH%s\n" "${C_WHITE}${C_BOLD}" "${C_RESET}"
    printf "  %s%s%s\n" "${C_DIM}" "────────────────────────────────────────────────────────────────────" "${C_RESET}"
    kv_row "Desktop App:" "luna-ai   (or short alias: luna)"
    kv_row "Terminal CLI:" "luna-cli"
    kv_row "Hyprland AI:" "luna-hypr --prompt   |   --selection   |   --voice"
    kv_row "App Launcher:" "Search 'Luna AI' in Rofi, Wofi, Fuzzel, or your DE menu"

    printf "\n  %sRECOMMENDED HYPRLAND KEYBINDINGS (~/.config/hypr/hyprland.conf)%s\n" "${C_DIM}" "${C_RESET}"
    printf "    %sbind = \$mainMod, SPACE, exec, luna-hypr --selection%s\n" "${C_CYAN}" "${C_RESET}"
    printf "    %sbind = \$mainMod SHIFT, SPACE, exec, luna-hypr --prompt%s\n" "${C_CYAN}" "${C_RESET}"
    printf "    %sbind = \$mainMod, V, exec, luna-hypr --voice%s\n" "${C_CYAN}" "${C_RESET}"

    if [[ "${#WARNINGS[@]}" -gt 0 ]]; then
        printf "\n  %sWARNINGS SUMMARY%s\n" "${C_YELLOW}${C_BOLD}" "${C_RESET}"
        local w
        for w in "${WARNINGS[@]}"; do
            printf "    • %s\n" "$w"
        done
    fi

    printf "\n"
}

# ------------------------------------------------------------------------------
# Main Entrypoint
# ------------------------------------------------------------------------------
main() {
    init_log
    detect_source_location
    detect_system
    print_banner

    if [[ "$DO_UNINSTALL" -eq 1 ]]; then
        run_uninstall
        exit 0
    fi

    print_system_report
    print_install_plan

    TOTAL_STEPS=7
    step_system_deps
    step_prepare_source
    step_python_env
    step_voice_models
    step_frontend_build
    step_launchers_and_desktop
    step_verify

    print_final_summary
}

main "$@"
