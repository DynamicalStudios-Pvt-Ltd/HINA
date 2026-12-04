import base64
import ctypes
import io
import json
import os
import shutil
import socket
import subprocess
import tempfile
import time
import urllib.parse
import urllib.request
import webbrowser
from ctypes import wintypes
from datetime import datetime

import pyperclip
from PIL import Image, ImageChops, ImageGrab

import memory_store
import selector_memory

MAX_OUTPUT_CHARS = 4500

APP_MAP = {
    "chrome": "chrome.exe",
    "vscode": "code",
    "code": "code",
    "notepad": "notepad.exe",
    "explorer": "explorer.exe",
    "terminal": "wt.exe",
    "wt": "wt.exe",
    "cmd": "cmd.exe",
    "powershell": "powershell.exe",
    "calc": "calc.exe",
    "settings": "ms-settings:",
    "taskmgr": "taskmgr.exe",
}

MEDIA_VK_MAP = {
    "mute": 0xAD,
    "volume_down": 0xAE,
    "volume_up": 0xAF,
    "next": 0xB0,
    "prev": 0xB1,
    "stop": 0xB2,
    "play_pause": 0xB3,
}

KEY_VK_MAP = {
    "ctrl": 0x11,
    "control": 0x11,
    "alt": 0x12,
    "shift": 0x10,
    "win": 0x5B,
    "enter": 0x0D,
    "return": 0x0D,
    "tab": 0x09,
    "esc": 0x1B,
    "escape": 0x1B,
    "space": 0x20,
    "backspace": 0x08,
    "delete": 0x2E,
    "up": 0x26,
    "down": 0x28,
    "left": 0x25,
    "right": 0x27,
    "f1": 0x70,
    "f2": 0x71,
    "f3": 0x72,
    "f4": 0x73,
    "f5": 0x74,
    "f11": 0x7A,
    "f12": 0x7B,
}

ORGANIZE_BUCKETS = {
    "Images": {".png", ".jpg", ".jpeg", ".gif", ".webp", ".bmp", ".svg", ".ico"},
    "Documents": {".pdf", ".doc", ".docx", ".txt", ".md", ".xlsx", ".csv", ".pptx"},
    "Archives": {".zip", ".rar", ".7z", ".tar", ".gz"},
    "Installers": {".exe", ".msi", ".msix"},
    "Audio_Video": {".mp3", ".wav", ".flac", ".mp4", ".mkv", ".mov", ".avi"},
    "Code": {".py", ".js", ".ts", ".html", ".css", ".json", ".ps1"},
}

LAST_UI_ELEMENTS: dict[int, dict] = {}
LAST_DIFF_FRAME = None
STARTUP_LNK = os.path.expandvars(r"%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup\HINA.lnk")


def get_lan_ip() -> str:
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        return "127.0.0.1"


def is_startup_enabled() -> bool:
    return os.path.isfile(STARTUP_LNK)


def set_startup_enabled(enabled: bool, vbs_path: str) -> str:
    if enabled:
        esc_lnk = STARTUP_LNK.replace("'", "''")
        esc_vbs = os.path.abspath(vbs_path).replace("'", "''")
        esc_dir = os.path.dirname(os.path.abspath(vbs_path)).replace("'", "''")
        ps = (
            "$ws = New-Object -ComObject WScript.Shell; "
            f"$sc = $ws.CreateShortcut('{esc_lnk}'); "
            f"$sc.TargetPath = '{esc_vbs}'; "
            f"$sc.WorkingDirectory = '{esc_dir}'; "
            "$sc.Save()"
        )
        run_ps(ps)
        return "Enabled Start with Windows."
    if os.path.isfile(STARTUP_LNK):
        os.remove(STARTUP_LNK)
    return "Disabled Start with Windows."


def run_ps(cmd: str, timeout: int = 30) -> str:
    # Write stdout/stderr to files instead of OS pipes so spawned GUI apps (e.g. VS Code)
    # inheriting handles cannot deadlock communicate() after PowerShell exits.
    tmp_dir = tempfile.mkdtemp(prefix="hina_ps_")
    out_path = os.path.join(tmp_dir, "out.txt")
    err_path = os.path.join(tmp_dir, "err.txt")
    proc = None
    try:
        with open(out_path, "wb") as out_f, open(err_path, "wb") as err_f:
            proc = subprocess.Popen(
                ["powershell", "-NoProfile", "-Command", cmd],
                stdin=subprocess.DEVNULL,
                stdout=out_f,
                stderr=err_f,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            )
            try:
                returncode = proc.wait(timeout=timeout)
            except subprocess.TimeoutExpired:
                try:
                    proc.kill()
                except Exception:
                    pass
                raise
        with open(out_path, "rb") as f:
            stdout_txt = f.read().decode("utf-8", errors="replace")
        with open(err_path, "rb") as f:
            stderr_txt = f.read().decode("utf-8", errors="replace")
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)
    out = stdout_txt + ("\n[STDERR]\n" + stderr_txt if stderr_txt else "")
    out = out.strip() or f"(Exited with code {returncode}, no output)"
    if len(out) > MAX_OUTPUT_CHARS:
        out = out[:MAX_OUTPUT_CHARS] + "\n... [truncated]"
    return f"ExitCode: {returncode}\n{out}"


def send_virtual_key(vk_code: int, steps: int = 1):
    user32 = ctypes.windll.user32
    keyeventf_keyup = 0x0002
    for _ in range(max(1, min(steps, 25))):
        user32.keybd_event(vk_code, 0, 0, 0)
        user32.keybd_event(vk_code, 0, keyeventf_keyup, 0)
        time.sleep(0.04)


def win32_mouse_click(x: int, y: int, button: str = "left"):
    user32 = ctypes.windll.user32
    user32.SetCursorPos(int(x), int(y))
    time.sleep(0.05)
    if button == "right":
        user32.mouse_event(0x0008, 0, 0, 0, 0)
        user32.mouse_event(0x0010, 0, 0, 0, 0)
    elif button == "double":
        for _ in range(2):
            user32.mouse_event(0x0002, 0, 0, 0, 0)
            user32.mouse_event(0x0004, 0, 0, 0, 0)
            time.sleep(0.06)
    else:
        user32.mouse_event(0x0002, 0, 0, 0, 0)
        user32.mouse_event(0x0004, 0, 0, 0, 0)


def win32_scroll(amount: int):
    ctypes.windll.user32.mouse_event(0x0800, 0, 0, int(amount), 0)


def win32_hotkey(keys: list[str]):
    user32 = ctypes.windll.user32
    keyeventf_keyup = 0x0002
    vks = []
    for k in keys:
        kl = k.strip().lower()
        if kl in KEY_VK_MAP:
            vks.append(KEY_VK_MAP[kl])
        elif len(kl) == 1:
            vks.append(ord(kl.upper()))
    if not vks:
        raise ValueError(f"No valid keys in {keys}")
    for vk in vks:
        user32.keybd_event(vk, 0, 0, 0)
        time.sleep(0.02)
    for vk in reversed(vks):
        user32.keybd_event(vk, 0, keyeventf_keyup, 0)
        time.sleep(0.02)


def _enum_visible_windows() -> list[tuple[int, str]]:
    user32 = ctypes.windll.user32
    results: list[tuple[int, str]] = []

    @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    def callback(hwnd, _lparam):
        if user32.IsWindowVisible(hwnd):
            length = user32.GetWindowTextLengthW(hwnd)
            if length > 0:
                buf = ctypes.create_unicode_buffer(length + 1)
                user32.GetWindowTextW(hwnd, buf, length + 1)
                title = buf.value.strip()
                if title:
                    results.append((hwnd, title))
        return True

    user32.EnumWindows(callback, 0)
    return results


def find_window(title_query: str) -> tuple[int, str] | None:
    q = title_query.strip().lower()
    for hwnd, title in _enum_visible_windows():
        if q in title.lower():
            return hwnd, title
    return None


def manage_window(action: str, title: str = "", mode: str = "maximize") -> str:
    user32 = ctypes.windll.user32
    if action == "list":
        wins = _enum_visible_windows()[:40]
        return "\n".join(f"{t} (hwnd={h})" for h, t in wins) or "(no visible windows)"
    if action == "minimize_all":
        win32_hotkey(["win", "d"])
        return "Minimized all windows (Win+D)."
    match = find_window(title) if title else None
    if not match:
        return f"Error: no visible window matching '{title}'."
    hwnd, full_title = match
    if action == "focus":
        user32.ShowWindow(hwnd, 9)
        user32.SetForegroundWindow(hwnd)
        return f"Focused window: {full_title}"
    if action == "close":
        user32.PostMessageW(hwnd, 0x0010, 0, 0)
        return f"Sent close to window: {full_title}"
    if action == "snap":
        sw = user32.GetSystemMetrics(0)
        sh = user32.GetSystemMetrics(1) - 48
        m = mode.lower()
        user32.ShowWindow(hwnd, 9)
        if m == "maximize":
            user32.ShowWindow(hwnd, 3)
        elif m == "minimize":
            user32.ShowWindow(hwnd, 6)
        elif m == "left":
            user32.MoveWindow(hwnd, 0, 0, sw // 2, sh, True)
        elif m == "right":
            user32.MoveWindow(hwnd, sw // 2, 0, sw // 2, sh, True)
        else:
            return f"Error: unknown snap mode '{mode}'."
        user32.SetForegroundWindow(hwnd)
        return f"Snapped '{full_title}' -> {m}"
    return f"Error: unknown window action '{action}'."


def capture_live_jpeg(max_width: int = 1280) -> tuple[bytes, int, int]:
    """Fast compressed JPEG frame of primary screen + native screen dimensions."""
    try:
        img = ImageGrab.grab()
        orig_w, orig_h = img.size
        if orig_w > max_width:
            new_h = int(orig_h * (max_width / orig_w))
            img = img.resize((max_width, new_h))
        buf = io.BytesIO()
        img.convert("RGB").save(buf, format="JPEG", quality=68, optimize=True)
        return buf.getvalue(), orig_w, orig_h
    except Exception:
        pass

    # Reliable GDI fallback via PowerShell CopyFromScreen
    ps = (
        "Add-Type -AssemblyName System.Windows.Forms; "
        "Add-Type -AssemblyName System.Drawing; "
        "$b = [System.Windows.Forms.Screen]::PrimaryScreen.Bounds; "
        "$bmp = New-Object System.Drawing.Bitmap $b.Width, $b.Height; "
        "$g = [System.Drawing.Graphics]::FromImage($bmp); "
        "$g.CopyFromScreen($b.X, $b.Y, 0, 0, $b.Size); "
        "$ms = New-Object System.IO.MemoryStream; "
        "$bmp.Save($ms, [System.Drawing.Imaging.ImageFormat]::Jpeg); "
        "$g.Dispose(); $bmp.Dispose(); "
        "Write-Output ($b.Width.ToString() + ',' + $b.Height.ToString() + ':' + [Convert]::ToBase64String($ms.ToArray()))"
    )
    proc = subprocess.run(["powershell", "-NoProfile", "-Command", ps], capture_output=True, text=True, timeout=15)
    raw = (proc.stdout or "").strip()
    if ":" not in raw:
        raise RuntimeError(f"Live capture failed: {proc.stderr}")
    dims, b64 = raw.split(":", 1)
    sw, sh = [int(x) for x in dims.split(",")]
    return base64.b64decode(b64), sw, sh


def capture_screenshot(
    base_dir: str,
    active_window_only: bool = False,
    annotate_ui: bool = True,
    window_title: str = "",
) -> tuple[str, str | None, str]:
    global LAST_UI_ELEMENTS
    out_dir = os.path.join(base_dir, "screenshots")
    os.makedirs(out_dir, exist_ok=True)
    out_path = os.path.join(out_dir, f"screen_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png")
    escaped = out_path.replace("'", "''")

    target_hwnd = 0
    if window_title:
        m = find_window(window_title)
        if m:
            target_hwnd = m[0]

    bounds_script = (
        "$bounds = [System.Windows.Forms.Screen]::PrimaryScreen.Bounds; "
        "$left = $bounds.X; $top = $bounds.Y; $width = $bounds.Width; $height = $bounds.Height;"
    )
    if active_window_only or target_hwnd:
        hwnd_expr = f"[IntPtr]({target_hwnd})" if target_hwnd else "[WinRect]::GetForegroundWindow()"
        bounds_script = (
            "Add-Type @'\n"
            "using System; using System.Runtime.InteropServices;\n"
            "public class WinRect { [DllImport(\"user32.dll\")] public static extern IntPtr GetForegroundWindow(); "
            "[DllImport(\"user32.dll\")] public static extern bool GetWindowRect(IntPtr hWnd, out RECT lpRect); }\n"
            "public struct RECT { public int Left; public int Top; public int Right; public int Bottom; }\n"
            "'@; "
            f"$hwnd = {hwnd_expr}; "
            "$r = New-Object RECT; [WinRect]::GetWindowRect($hwnd, [ref]$r) | Out-Null; "
            "$left = $r.Left; $top = $r.Top; $width = [Math]::Max(200, $r.Right - $r.Left); "
            "$height = [Math]::Max(200, $r.Bottom - $r.Top);"
        )

    uia_script = ""
    if annotate_ui:
        root_expr = (
            f"$root = [System.Windows.Automation.AutomationElement]::FromHandle([IntPtr]({target_hwnd})); "
            if target_hwnd
            else (
                "$root = [System.Windows.Automation.AutomationElement]::FocusedElement; "
                "if ($null -eq $root) { $root = [System.Windows.Automation.AutomationElement]::RootElement } "
                "else { "
                "  $walker = [System.Windows.Automation.TreeWalker]::ControlViewWalker; "
                "  while ($true) { "
                "    $p = $walker.GetParent($root); "
                "    if ($null -eq $p -or $p -eq [System.Windows.Automation.AutomationElement]::RootElement) { break }; "
                "    $root = $p "
                "  } "
                "}; "
            )
        )
        uia_script = (
            "Add-Type -AssemblyName UIAutomationClient; "
            "Add-Type -AssemblyName UIAutomationTypes; "
            f"{root_expr}"
            "$cond = New-Object System.Windows.Automation.PropertyCondition([System.Windows.Automation.AutomationElement]::IsOffscreenProperty, $false); "
            "$els = $root.FindAll([System.Windows.Automation.TreeScope]::Descendants, $cond); "
            "$idx = 1; $items = @(); "
            "$font = New-Object System.Drawing.Font('Arial', 10, [System.Drawing.FontStyle]::Bold); "
            "$pen = New-Object System.Drawing.Pen([System.Drawing.Color]::Red, 2); "
            "$bgBrush = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::Red); "
            "$fgBrush = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::White); "
            "foreach ($el in $els) { "
            "  if ($idx -gt 35) { break }; "
            "  $ct = $el.Current.ControlType.ProgrammaticName -replace 'ControlType\\.', ''; "
            "  if ($ct -notin @('Button','Edit','Hyperlink','MenuItem','TabItem','CheckBox','ComboBox')) { continue }; "
            "  $rect = $el.Current.BoundingRectangle; "
            "  if ($rect.Width -lt 10 -or $rect.Height -lt 10 -or [double]::IsInfinity($rect.Left)) { continue }; "
            "  $rx = [int]($rect.Left - $left); $ry = [int]($rect.Top - $top); "
            "  $rw = [int]$rect.Width; $rh = [int]$rect.Height; "
            "  if ($rx -lt 0 -or $ry -lt 0 -or $rx -ge $width -or $ry -ge $height) { continue }; "
            "  $cx = [int]($rect.Left + $rect.Width / 2); $cy = [int]($rect.Top + $rect.Height / 2); "
            "  $name = ($el.Current.Name -replace '[\\r\\n]+', ' ').Trim(); "
            "  if ($name.Length -gt 30) { $name = $name.Substring(0, 30) }; "
            "  $aid = ($el.Current.AutomationId -replace '[\\r\\n]+', ' ').Trim(); "
            "  $gfx.DrawRectangle($pen, $rx, $ry, $rw, $rh); "
            "  $gfx.FillRectangle($bgBrush, $rx, $ry, 24, 16); "
            "  $gfx.DrawString(\"$idx\", $font, $fgBrush, $rx + 2, $ry + 1); "
            "  $items += [PSCustomObject]@{ id=$idx; x=$cx; y=$cy; ct=$ct; name=$name; aid=$aid; label=\"$ct`: $name\" }; "
            "  $idx++ "
            "}; "
            "Write-Output ('UI_JSON:' + ($items | ConvertTo-Json -Compress));"
        )

    ps = (
        "Add-Type -AssemblyName System.Windows.Forms; "
        "Add-Type -AssemblyName System.Drawing; "
        f"{bounds_script} "
        "$bmp = New-Object System.Drawing.Bitmap $width, $height; "
        "$gfx = [System.Drawing.Graphics]::FromImage($bmp); "
        "$gfx.CopyFromScreen($left, $top, 0, 0, (New-Object System.Drawing.Size($width, $height))); "
        f"{uia_script} "
        f"$bmp.Save('{escaped}', [System.Drawing.Imaging.ImageFormat]::Png); "
        "$gfx.Dispose(); $bmp.Dispose();"
    )

    out = run_ps(ps, timeout=25)
    legend_lines = []
    if annotate_ui and "UI_JSON:" in out:
        LAST_UI_ELEMENTS = {}
        try:
            raw_json = out.split("UI_JSON:", 1)[1].strip().splitlines()[0]
            parsed = json.loads(raw_json)
            if isinstance(parsed, dict):
                parsed = [parsed]
            for item in parsed:
                eid = int(item["id"])
                LAST_UI_ELEMENTS[eid] = {
                    "x": int(item["x"]),
                    "y": int(item["y"]),
                    "ct": item.get("ct", ""),
                    "name": item.get("name", ""),
                    "aid": item.get("aid", ""),
                    "label": item.get("label", ""),
                }
                legend_lines.append(f"[{eid}] {item['label']}")
        except Exception:
            pass

    if not os.path.isfile(out_path):
        return out, None, ""

    with open(out_path, "rb") as f:
        b64 = base64.b64encode(f.read()).decode("ascii")
    return out_path, b64, "\n".join(legend_lines)


def click_ui_element(element_id: int, button: str = "left", target_label: str = "") -> str:
    if element_id in LAST_UI_ELEMENTS:
        info = LAST_UI_ELEMENTS[element_id]
        win32_mouse_click(info["x"], info["y"], button)
        lbl = info.get("name") or info.get("label") or target_label
        if lbl:
            selector_memory.upsert_selector("uia", "desktop", lbl, control_type=info.get("ct", ""), automation_id=info.get("aid", ""), x=info["x"], y=info["y"])
        return f"Clicked element [{element_id}] ({info['label']}) at ({info['x']}, {info['y']})."
    healed = _heal_uia_by_ocr(target_label)
    if healed:
        hx, hy, src = healed
        win32_mouse_click(hx, hy, button)
        return f"Self-healed target '{target_label}' via {src} and clicked at ({hx}, {hy})."
    return f"Error: UI element #{element_id} not found. Run 'get_ui_tree' or 'screenshot' first."


def _heal_uia_by_ocr(target_label: str) -> tuple[int, int, str] | None:
    lbl = (target_label or "").strip()
    if not lbl:
        return None
    base_dir = memory_store.get_app_dir()
    ocr_out = ocr_screen(base_dir)
    low = lbl.lower()
    for line in ocr_out.splitlines():
        if line.startswith("(") and ")" in line:
            coords, txt = line[1:].split(")", 1)
            if low in txt.lower():
                try:
                    hx, hy = [int(p.strip()) for p in coords.split(",", 1)]
                    selector_memory.upsert_selector("uia", "desktop", lbl, x=hx, y=hy, healed=True)
                    selector_memory.record_failure("uia", lbl, "UIA element miss", f"healed_via_ocr ({hx},{hy})")
                    return hx, hy, "WinRT OCR"
                except Exception:
                    continue
    cached = selector_memory.lookup_selector("uia", "desktop", lbl)
    if cached and cached.get("x") and cached.get("y"):
        return int(cached["x"]), int(cached["y"]), "SQLite selector cache"
    return None


def get_ui_tree(window_title: str = "", max_elements: int = 60) -> str:
    """Fast structured Windows UIA accessibility tree inspection with zero image overhead."""
    global LAST_UI_ELEMENTS
    target_hwnd = 0
    resolved_title = window_title or "foreground"
    if window_title:
        m = find_window(window_title)
        if m:
            target_hwnd, resolved_title = m[0], m[1]
    root_expr = (
        f"$root = [System.Windows.Automation.AutomationElement]::FromHandle([IntPtr]({target_hwnd})); "
        if target_hwnd
        else (
            "$root = [System.Windows.Automation.AutomationElement]::FocusedElement; "
            "if ($null -eq $root) { $root = [System.Windows.Automation.AutomationElement]::RootElement } "
            "else { "
            "  $walker = [System.Windows.Automation.TreeWalker]::ControlViewWalker; "
            "  while ($true) { "
            "    $p = $walker.GetParent($root); "
            "    if ($null -eq $p -or $p -eq [System.Windows.Automation.AutomationElement]::RootElement) { break }; "
            "    $root = $p "
            "  } "
            "}; "
        )
    )
    cap = max(10, min(int(max_elements or 60), 120))
    ps = (
        "Add-Type -AssemblyName UIAutomationClient; "
        "Add-Type -AssemblyName UIAutomationTypes; "
        f"{root_expr}"
        "$cond = New-Object System.Windows.Automation.PropertyCondition([System.Windows.Automation.AutomationElement]::IsOffscreenProperty, $false); "
        "$els = $root.FindAll([System.Windows.Automation.TreeScope]::Descendants, $cond); "
        "$idx = 1; $items = @(); "
        "foreach ($el in $els) { "
        f"  if ($idx -gt {cap}) {{ break }}; "
        "  $ct = $el.Current.ControlType.ProgrammaticName -replace 'ControlType\\.', ''; "
        "  if ($ct -notin @('Button','Edit','Hyperlink','MenuItem','TabItem','CheckBox','ComboBox','Text')) { continue }; "
        "  $rect = $el.Current.BoundingRectangle; "
        "  if ($rect.Width -lt 6 -or $rect.Height -lt 6 -or [double]::IsInfinity($rect.Left)) { continue }; "
        "  $name = ($el.Current.Name -replace '[\\r\\n]+', ' ').Trim(); "
        "  if (-not $name -and $ct -eq 'Text') { continue }; "
        "  if ($name.Length -gt 45) { $name = $name.Substring(0, 45) }; "
        "  $aid = ($el.Current.AutomationId -replace '[\\r\\n]+', ' ').Trim(); "
        "  $cx = [int]($rect.Left + $rect.Width / 2); $cy = [int]($rect.Top + $rect.Height / 2); "
        "  $items += [PSCustomObject]@{ id=$idx; x=$cx; y=$cy; w=[int]$rect.Width; h=[int]$rect.Height; ct=$ct; name=$name; aid=$aid; label=\"$ct`: $name\" }; "
        "  $idx++ "
        "}; "
        "Write-Output ('UIA_TREE:' + (ConvertTo-Json -InputObject @($items) -Compress));"
    )
    out = run_ps(ps, timeout=20)
    if "UIA_TREE:" not in out:
        return f"UIA tree unavailable for '{resolved_title}': {out}"
    after = out.split("UIA_TREE:", 1)[1].strip()
    raw_json = after.splitlines()[0] if after else "[]"
    try:
        parsed = json.loads(raw_json) if raw_json else []
        if isinstance(parsed, dict):
            parsed = [parsed]
    except Exception:
        return "UIA tree parse returned empty."
    LAST_UI_ELEMENTS = {}
    lines = [f"Window UIA Tree ({resolved_title}) — {len(parsed)} interactive elements (ZERO screenshot cost):"]
    for item in parsed:
        eid = int(item["id"])
        LAST_UI_ELEMENTS[eid] = {
            "x": int(item["x"]),
            "y": int(item["y"]),
            "ct": item.get("ct", ""),
            "name": item.get("name", ""),
            "aid": item.get("aid", ""),
            "label": item.get("label", ""),
        }
        aid_part = f" aid={item['aid']}" if item.get("aid") else ""
        lines.append(f"[{eid}] {item['ct']}: \"{item.get('name', '')}\"{aid_part} @({item['x']},{item['y']})")
        if item.get("name"):
            selector_memory.upsert_selector(
                "uia", resolved_title[:60], item["name"],
                control_type=item.get("ct", ""), automation_id=item.get("aid", ""),
                x=int(item["x"]), y=int(item["y"]),
            )
    return "\n".join(lines)[:MAX_OUTPUT_CHARS]


def capture_screen_diff(base_dir: str, region: list[int] | None = None) -> tuple[str, str | None, str]:
    """Capture a lightweight cropped bounding-box screen diff (or custom [x,y,w,h] crop)."""
    global LAST_DIFF_FRAME
    out_dir = os.path.join(base_dir, "screenshots")
    os.makedirs(out_dir, exist_ok=True)
    out_path = os.path.join(out_dir, f"diff_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png")
    try:
        cur = ImageGrab.grab().convert("RGB")
    except Exception:
        try:
            jpg_bytes, _, _ = capture_live_jpeg(max_width=1920)
            cur = Image.open(io.BytesIO(jpg_bytes)).convert("RGB")
        except Exception as exc:
            return f"Screen diff unavailable: {exc}", None, ""
    bbox = None
    note = ""
    if isinstance(region, (list, tuple)) and len(region) == 4:
        rx, ry, rw, rh = [int(v) for v in region]
        bbox = (max(0, rx), max(0, ry), min(cur.width, rx + max(20, rw)), min(cur.height, ry + max(20, rh)))
        note = f"Cropped region bbox={bbox}"
    elif LAST_DIFF_FRAME is not None and LAST_DIFF_FRAME.size == cur.size:
        diff = ImageChops.difference(LAST_DIFF_FRAME, cur)
        bbox = diff.getbbox()
        if bbox:
            pad = 24
            bbox = (max(0, bbox[0] - pad), max(0, bbox[1] - pad), min(cur.width, bbox[2] + pad), min(cur.height, bbox[3] + pad))
            note = f"Changed bounding_box={bbox} ({bbox[2]-bbox[0]}x{bbox[3]-bbox[1]})"
    LAST_DIFF_FRAME = cur
    cropped = cur.crop(bbox) if bbox else cur
    if not bbox:
        if cropped.width > 1280:
            cropped = cropped.resize((1280, int(cropped.height * (1280 / cropped.width))))
        note = f"Initial/unchanged baseline capture ({cropped.width}x{cropped.height})"
    cropped.save(out_path, format="PNG", optimize=True)
    with open(out_path, "rb") as f:
        b64 = base64.b64encode(f.read()).decode("ascii")
    return out_path, b64, note


def bg_uia_action(element_id: int, action: str = "click", text: str = "", target_label: str = "") -> str:
    if element_id not in LAST_UI_ELEMENTS:
        healed = _heal_uia_by_ocr(target_label)
        if healed:
            hx, hy, src = healed
            win32_mouse_click(hx, hy, "left")
            if action == "type" and text:
                pyperclip.copy(text)
                win32_hotkey(["ctrl", "v"])
            return f"Self-healed '{target_label}' via {src} at ({hx}, {hy}) and executed {action}."
        return f"Error: UI element #{element_id} not found. Run 'get_ui_tree' or 'screenshot' first."
    info = LAST_UI_ELEMENTS[element_id]
    cx, cy = info["x"], info["y"]
    lbl = info.get("name") or info.get("label") or target_label
    esc_text = text.replace("'", "''")
    ps = (
        "Add-Type -AssemblyName UIAutomationClient; "
        "Add-Type -AssemblyName UIAutomationTypes; "
        f"$el = [System.Windows.Automation.AutomationElement]::FromPoint([System.Windows.Point]::new({cx}, {cy})); "
        "if ($null -eq $el) { Write-Output 'UIA_MISS'; exit 0 }; "
    )
    if action == "type":
        ps += (
            "$vp = $null; "
            "if ($el.TryGetCurrentPattern([System.Windows.Automation.ValuePattern]::Pattern, [ref]$vp)) { "
            f"  $vp.SetValue('{esc_text}'); Write-Output 'UIA_SET_VALUE_OK' "
            "} else { Write-Output 'UIA_UNSUPPORTED' }"
        )
    else:
        ps += (
            "$p = $null; "
            "if ($el.TryGetCurrentPattern([System.Windows.Automation.InvokePattern]::Pattern, [ref]$p)) { "
            "  $p.Invoke(); Write-Output 'UIA_INVOKE_OK' "
            "} elseif ($el.TryGetCurrentPattern([System.Windows.Automation.TogglePattern]::Pattern, [ref]$p)) { "
            "  $p.Toggle(); Write-Output 'UIA_TOGGLE_OK' "
            "} elseif ($el.TryGetCurrentPattern([System.Windows.Automation.SelectionItemPattern]::Pattern, [ref]$p)) { "
            "  $p.Select(); Write-Output 'UIA_SELECT_OK' "
            "} else { Write-Output 'UIA_UNSUPPORTED' }"
        )
    out = run_ps(ps, timeout=15)
    if "_OK" in out:
        if lbl:
            selector_memory.upsert_selector("uia", "desktop", lbl, control_type=info.get("ct", ""), automation_id=info.get("aid", ""), x=cx, y=cy)
        return f"Background UIA {action} succeeded on [{element_id}] ({info['label']}) without moving mouse."
    healed = _heal_uia_by_ocr(lbl)
    if healed:
        hx, hy, src = healed
        win32_mouse_click(hx, hy, "left")
        if action == "type" and text:
            pyperclip.copy(text)
            win32_hotkey(["ctrl", "v"])
        return f"UIA missed; self-healed '{lbl}' via {src} at ({hx}, {hy}) and executed {action}."
    if action == "click":
        win32_mouse_click(cx, cy, "left")
        return f"UIA pattern unsupported; fell back to cursor click at ({cx}, {cy})."
    return f"Background UIA {action} unsupported on [{element_id}]: {out}"


def ocr_screen(base_dir: str, image_path: str = "") -> str:
    if not image_path:
        path, b64, _ = capture_screenshot(base_dir, active_window_only=False, annotate_ui=False)
        if not b64:
            return f"Error capturing screenshot for OCR: {path}"
        image_path = path
    if not os.path.isfile(image_path):
        return f"Error: image not found: {image_path}"

    escaped = os.path.abspath(image_path).replace("'", "''")
    ps = (
        "Add-Type -AssemblyName System.Runtime.WindowsRuntime; "
        "$asTask = ([System.WindowsRuntimeSystemExtensions].GetMethods() | "
        "  Where-Object { $_.Name -eq 'AsTask' -and $_.GetParameters().Count -eq 1 -and "
        "  $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1' })[0]; "
        "function Await($op, $type) { "
        "  $m = $asTask.MakeGenericMethod($type); "
        "  $t = $m.Invoke($null, @($op)); $t.Wait(); return $t.Result "
        "}; "
        "[Windows.Storage.StorageFile, Windows.Storage, ContentType=WindowsRuntime] | Out-Null; "
        "[Windows.Graphics.Imaging.BitmapDecoder, Windows.Graphics.Imaging, ContentType=WindowsRuntime] | Out-Null; "
        "[Windows.Media.Ocr.OcrEngine, Windows.Foundation, ContentType=WindowsRuntime] | Out-Null; "
        f"$file = Await ([Windows.Storage.StorageFile]::GetFileFromPathAsync('{escaped}')) ([Windows.Storage.StorageFile]); "
        "$stream = Await ($file.OpenAsync([Windows.Storage.FileAccessMode]::Read)) ([Windows.Storage.Streams.IRandomAccessStream]); "
        "$dec = Await ([Windows.Graphics.Imaging.BitmapDecoder]::CreateAsync($stream)) ([Windows.Graphics.Imaging.BitmapDecoder]); "
        "$bmp = Await ($dec.GetSoftwareBitmapAsync()) ([Windows.Graphics.Imaging.SoftwareBitmap]); "
        "$ocr = [Windows.Media.Ocr.OcrEngine]::TryCreateFromUserProfileLanguages(); "
        "$res = Await ($ocr.RecognizeAsync($bmp)) ([Windows.Media.Ocr.OcrResult]); "
        "foreach ($line in $res.Lines) { "
        "  $w = $line.Words[0]; $r = $w.BoundingRect; "
        "  $cx = [int]($r.X + $r.Width / 2); $cy = [int]($r.Y + $r.Height / 2); "
        "  Write-Output \"($cx,$cy) $($line.Text)\" "
        "}"
    )
    return run_ps(ps, timeout=25)


def organize_folder(folder_path: str) -> str:
    if not os.path.isdir(folder_path):
        return f"Error: folder not found: {folder_path}"
    moved = 0
    for name in os.listdir(folder_path):
        src = os.path.join(folder_path, name)
        if not os.path.isfile(src):
            continue
        ext = os.path.splitext(name)[1].lower()
        bucket = "Other"
        for b_name, exts in ORGANIZE_BUCKETS.items():
            if ext in exts:
                bucket = b_name
                break
        dest_dir = os.path.join(folder_path, bucket)
        os.makedirs(dest_dir, exist_ok=True)
        dest = os.path.join(dest_dir, name)
        if os.path.exists(dest):
            stem, suffix = os.path.splitext(name)
            dest = os.path.join(dest_dir, f"{stem}_{int(time.time())}{suffix}")
        shutil.move(src, dest)
        moved += 1
    return f"Organized {moved} files in '{folder_path}'."


def quick_app_action(target: str, query: str = "") -> str:
    t = target.strip().lower()
    q = urllib.parse.quote_plus(query.strip()) if query else ""
    if t == "youtube":
        url = f"https://www.youtube.com/results?search_query={q}" if q else "https://www.youtube.com"
        webbrowser.open(url)
        return f"Opened YouTube: {url}"
    if t == "whatsapp":
        webbrowser.open("https://web.whatsapp.com")
        return "Opened WhatsApp Web."
    if t == "spotify":
        if q:
            webbrowser.open(f"https://open.spotify.com/search/{q}")
            return f"Opened Spotify search for '{query}'."
        subprocess.Popen("spotify.exe", shell=True)
        return "Launched Spotify."
    if t == "gmail":
        webbrowser.open("https://mail.google.com")
        return "Opened Gmail."
    return f"Error: unknown quick target '{target}'."


def git_tool(repo_path: str, action: str = "status", message: str = "") -> str:
    if not repo_path or not os.path.isdir(repo_path):
        return f"Error: directory not found: {repo_path}"
    act = (action or "status").strip().lower()
    if act == "status":
        cmd = ["git", "status", "-sb"]
    elif act == "diff":
        cmd = ["git", "diff", "--stat"]
    elif act == "log":
        cmd = ["git", "log", "-n", "10", "--oneline"]
    elif act == "checkpoint":
        msg = message.strip() or f"Body checkpoint {datetime.now().strftime('%Y-%m-%d %H:%M')}"
        subprocess.run(["git", "add", "-A"], cwd=repo_path, capture_output=True, text=True, timeout=15)
        res = subprocess.run(
            ["git", "commit", "-m", msg], cwd=repo_path, capture_output=True, text=True, timeout=15
        )
        return (res.stdout or res.stderr).strip()[:MAX_OUTPUT_CHARS]
    else:
        return f"Error: unknown git action '{act}'."
    res = subprocess.run(cmd, cwd=repo_path, capture_output=True, text=True, timeout=15)
    out = (res.stdout or res.stderr).strip() or "(clean / no output)"
    return out[:MAX_OUTPUT_CHARS]


def pc_power(action: str) -> str:
    act = (action or "battery_wifi").strip().lower()
    if act == "lock_screen":
        ctypes.windll.user32.LockWorkStation()
        return "Locked Windows workstation."
    if act == "display_off":
        # SC_MONITORPOWER = 0xF170, power off = 2
        ctypes.windll.user32.SendMessageW(0xFFFF, 0x0112, 0xF170, 2)
        return "Turned display off."
    if act == "sleep":
        run_ps("rundll32.exe powrprof.dll,SetSuspendState 0,1,0")
        return "Triggered system sleep."
    if act == "empty_recycle_bin":
        return run_ps("Clear-RecycleBin -Force -ErrorAction SilentlyContinue; Write-Output 'Recycle Bin emptied.'")
    if act == "battery_wifi":
        ps = (
            "$bat = Get-CimInstance Win32_Battery -ErrorAction SilentlyContinue; "
            "if ($bat) { Write-Output ('Battery: ' + $bat.EstimatedChargeRemaining + '% (Status=' + $bat.BatteryStatus + ')') } "
            "else { Write-Output 'Battery: Desktop / AC' }; "
            "(netsh wlan show interfaces | Select-String 'SSID|Signal') -join \"`n\""
        )
        return run_ps(ps)
    return f"Error: unknown pc_power action '{act}'."


def set_brightness(level: int) -> str:
    lvl = max(0, min(100, int(level)))
    ps = f"(Get-WmiObject -Namespace root/WMI -Class WmiMonitorBrightnessMethods).WmiSetBrightness(1, {lvl}); Write-Output 'Brightness set to {lvl}%'"
    return run_ps(ps)


def kill_process(target: str) -> str:
    if not target:
        return "Error: missing process name or PID."
    t = str(target).strip()
    if t.isdigit():
        return run_ps(f"Stop-Process -Id {t} -Force; Write-Output 'Stopped PID {t}'")
    esc = t.replace("'", "''")
    return run_ps(f"Stop-Process -Name '{esc}' -Force; Write-Output 'Stopped process {esc}'")


def download_file(url: str, dest_path: str = "") -> str:
    if not url:
        return "Error: missing 'url'."
    if not dest_path:
        fname = os.path.basename(urllib.parse.urlparse(url).path) or f"download_{int(time.time())}"
        dest_path = os.path.join(os.path.expanduser(r"~\Downloads"), fname)
    os.makedirs(os.path.dirname(os.path.abspath(dest_path)), exist_ok=True)
    urllib.request.urlretrieve(url, dest_path)
    return f"Downloaded to: {dest_path} ({os.path.getsize(dest_path)} bytes)"


def windows_notify(title: str, message: str) -> str:
    t = (title or "HINA").replace("'", "''")
    m = (message or "").replace("'", "''")
    ps = (
        "Add-Type -AssemblyName System.Windows.Forms; "
        "$n = New-Object System.Windows.Forms.NotifyIcon; "
        "$n.Icon = [System.Drawing.SystemIcons]::Information; "
        "$n.Visible = $true; "
        f"$n.ShowBalloonTip(4000, '{t}', '{m}', [System.Windows.Forms.ToolTipIcon]::Info); "
        "Start-Sleep -Milliseconds 500; $n.Dispose()"
    )
    return run_ps(ps)


def find_adb() -> str | None:
    found = shutil.which("adb")
    if found:
        return found
    candidates = [
        os.path.expandvars(r"%LOCALAPPDATA%\Android\Sdk\platform-tools\adb.exe"),
        r"C:\platform-tools\adb.exe",
    ]
    for c in candidates:
        if os.path.isfile(c):
            return c
    return None


def android_adb(base_dir: str, action: str, args: dict) -> tuple[str, str | None]:
    adb = find_adb()
    if not adb:
        return (
            "Error: 'adb' is not installed. Install Android Platform Tools "
            "(`winget install Google.PlatformTools`) and enable USB/Wireless Debugging on your phone.",
            None,
        )

    def run_adb(*cmd_args: str, timeout: int = 20) -> subprocess.CompletedProcess:
        return subprocess.run([adb, *cmd_args], capture_output=True, text=True, timeout=timeout)

    act = (action or "devices").strip().lower()
    if act == "devices":
        res = run_adb("devices", "-l")
        return (res.stdout or res.stderr).strip(), None
    if act == "tap":
        x, y = args.get("x"), args.get("y")
        if x is None or y is None:
            return "Error: 'x' and 'y' required for Android tap.", None
        res = run_adb("shell", "input", "tap", str(int(x)), str(int(y)))
        return f"Android tapped ({x}, {y}). {res.stderr.strip()}".strip(), None
    if act == "swipe":
        x1, y1 = int(args.get("x", 500)), int(args.get("y", 1200))
        x2, y2 = int(args.get("x2", 500)), int(args.get("y2", 400))
        dur = int(args.get("duration_ms", 300))
        run_adb("shell", "input", "swipe", str(x1), str(y1), str(x2), str(y2), str(dur))
        return f"Android swiped ({x1},{y1}) -> ({x2},{y2}).", None
    if act == "text":
        txt = (args.get("text") or "").replace(" ", "%s")
        if not txt:
            return "Error: missing 'text' for Android.", None
        run_adb("shell", "input", "text", txt)
        return "Typed text on Android.", None
    if act == "key":
        kc = str(args.get("keycode") or "KEYCODE_HOME")
        run_adb("shell", "input", "keyevent", kc)
        return f"Sent Android keyevent: {kc}", None
    if act == "open_app":
        pkg = (args.get("package") or "").strip()
        if not pkg:
            return "Error: missing 'package' name.", None
        res = run_adb("shell", "monkey", "-p", pkg, "-c", "android.intent.category.LAUNCHER", "1")
        return f"Launched Android app {pkg}: {(res.stdout or res.stderr).strip()}", None
    if act == "install_apk":
        apk_path = args.get("path", "")
        if not apk_path or not os.path.isfile(apk_path):
            return f"Error: APK file not found: {apk_path}", None
        res = run_adb("install", "-r", apk_path, timeout=90)
        return (res.stdout or res.stderr).strip(), None
    if act == "screenshot":
        out_dir = os.path.join(base_dir, "screenshots")
        os.makedirs(out_dir, exist_ok=True)
        out_path = os.path.join(out_dir, f"phone_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png")
        raw = subprocess.run([adb, "exec-out", "screencap", "-p"], capture_output=True, timeout=15)
        if raw.returncode != 0 or not raw.stdout:
            return f"Error capturing Android screen: {raw.stderr.decode('utf-8', 'replace')}", None
        with open(out_path, "wb") as f:
            f.write(raw.stdout)
        b64 = base64.b64encode(raw.stdout).decode("ascii")
        return f"Captured Android phone screenshot: {out_path}", b64

    return f"Error: unknown android_adb action '{act}'.", None
