"""Hidden Windows Virtual Desktop (CreateDesktopW) worker for out-of-sight PC automation."""
import ctypes
import subprocess
from ctypes import wintypes


user32 = ctypes.WinDLL("user32", use_last_error=True)
kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)

GENERIC_ALL = 0x10000000
DESKTOP_ALL_ACCESS = 0x000F01FF
CREATE_NEW_CONSOLE = 0x00000010
CREATE_NO_WINDOW = 0x08000000
STARTF_USESHOWWINDOW = 0x00000001
SW_HIDE = 0
SW_SHOWNORMAL = 1


class STARTUPINFOW(ctypes.Structure):
    _fields_ = [
        ("cb", wintypes.DWORD),
        ("lpReserved", wintypes.LPWSTR),
        ("lpDesktop", wintypes.LPWSTR),
        ("lpTitle", wintypes.LPWSTR),
        ("dwX", wintypes.DWORD),
        ("dwY", wintypes.DWORD),
        ("dwXSize", wintypes.DWORD),
        ("dwYSize", wintypes.DWORD),
        ("dwXCountChars", wintypes.DWORD),
        ("dwYCountChars", wintypes.DWORD),
        ("dwFillAttribute", wintypes.DWORD),
        ("dwFlags", wintypes.DWORD),
        ("wShowWindow", wintypes.WORD),
        ("cbReserved2", wintypes.WORD),
        ("lpReserved2", ctypes.POINTER(wintypes.BYTE)),
        ("hStdInput", wintypes.HANDLE),
        ("hStdOutput", wintypes.HANDLE),
        ("hStdError", wintypes.HANDLE),
    ]


class PROCESS_INFORMATION(ctypes.Structure):
    _fields_ = [
        ("hProcess", wintypes.HANDLE),
        ("hThread", wintypes.HANDLE),
        ("dwProcessId", wintypes.DWORD),
        ("dwThreadId", wintypes.DWORD),
    ]


user32.CreateDesktopW.argtypes = [wintypes.LPCWSTR, wintypes.LPCWSTR, ctypes.c_void_p, wintypes.DWORD, wintypes.DWORD, ctypes.c_void_p]
user32.CreateDesktopW.restype = wintypes.HANDLE
user32.OpenDesktopW.argtypes = [wintypes.LPCWSTR, wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
user32.OpenDesktopW.restype = wintypes.HANDLE
user32.CloseDesktop.argtypes = [wintypes.HANDLE]
user32.CloseDesktop.restype = wintypes.BOOL

kernel32.CreateProcessW.argtypes = [
    wintypes.LPCWSTR, wintypes.LPWSTR, ctypes.c_void_p, ctypes.c_void_p,
    wintypes.BOOL, wintypes.DWORD, ctypes.c_void_p, wintypes.LPCWSTR,
    ctypes.POINTER(STARTUPINFOW), ctypes.POINTER(PROCESS_INFORMATION),
]
kernel32.CreateProcessW.restype = wintypes.BOOL
kernel32.CloseHandle.argtypes = [wintypes.HANDLE]


_ACTIVE_DESKTOPS: dict[str, int] = {}
_SPAWNED_PIDS: list[dict] = []


def ensure_hidden_desktop(name: str = "HINA_WorkerDesktop") -> tuple[bool, str]:
    clean = (name or "HINA_WorkerDesktop").strip()
    if clean in _ACTIVE_DESKTOPS:
        return True, clean
    hdesk = user32.OpenDesktopW(clean, 0, False, DESKTOP_ALL_ACCESS)
    if not hdesk:
        hdesk = user32.CreateDesktopW(clean, None, None, 0, GENERIC_ALL, None)
    if not hdesk:
        err = ctypes.get_last_error()
        return False, f"CreateDesktopW failed (Win32 error={err})"
    _ACTIVE_DESKTOPS[clean] = int(hdesk)
    return True, clean


def launch_on_hidden_desktop(
    command_line: str,
    desktop_name: str = "HINA_WorkerDesktop",
    working_dir: str | None = None,
    hidden_window: bool = False,
) -> dict:
    """Launch an application or script on a hidden Windows Virtual Desktop without touching the user's screen."""
    cmd = (command_line or "").strip()
    if not cmd:
        return {"ok": False, "error": "Missing command_line"}

    ok, info = ensure_hidden_desktop(desktop_name)
    if not ok:
        return {"ok": False, "error": info}

    si = STARTUPINFOW()
    si.cb = ctypes.sizeof(STARTUPINFOW)
    si.lpDesktop = f"WinSta0\\{info}"
    si.dwFlags = STARTF_USESHOWWINDOW
    si.wShowWindow = SW_HIDE if hidden_window else SW_SHOWNORMAL
    pi = PROCESS_INFORMATION()

    cmd_buf = ctypes.create_unicode_buffer(cmd)
    flags = CREATE_NO_WINDOW if hidden_window else CREATE_NEW_CONSOLE
    created = kernel32.CreateProcessW(
        None, cmd_buf, None, None, False, flags, None, working_dir, ctypes.byref(si), ctypes.byref(pi)
    )
    if not created:
        err = ctypes.get_last_error()
        return {"ok": False, "error": f"CreateProcessW on desktop '{info}' failed (Win32 error={err})"}

    pid = int(pi.dwProcessId)
    kernel32.CloseHandle(pi.hThread)
    kernel32.CloseHandle(pi.hProcess)
    entry = {"pid": pid, "desktop": info, "command": cmd}
    _SPAWNED_PIDS.append(entry)
    return {"ok": True, **entry}


def list_worker_processes() -> list[dict]:
    return list(_SPAWNED_PIDS[-25:])


def cleanup_desktop(name: str = "HINA_WorkerDesktop") -> str:
    hdesk = _ACTIVE_DESKTOPS.pop(name, None)
    for item in list(_SPAWNED_PIDS):
        if item.get("desktop") == name:
            subprocess.run(["taskkill", "/PID", str(item["pid"]), "/F"], capture_output=True)
    if hdesk:
        user32.CloseDesktop(wintypes.HANDLE(hdesk))
    return f"Closed worker desktop '{name}' and cleaned up spawned processes."
