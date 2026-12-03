"""GitHub Release Auto-Updater & Version Checker for HINA."""
import json
import os
import subprocess
import sys
import tempfile
import urllib.request


APP_VERSION = "2.0.0"
GITHUB_REPO = "DynamicalStudios-Pvt-Ltd/HINA"
RELEASES_LATEST_URL = f"https://api.github.com/repos/{GITHUB_REPO}/releases/latest"


def _parse_ver(v: str) -> tuple[int, ...]:
    clean = (v or "0").strip().lstrip("vV").split("-", 1)[0]
    parts = []
    for seg in clean.split("."):
        try:
            parts.append(int(seg))
        except ValueError:
            parts.append(0)
    return tuple(parts)


def check_for_updates() -> dict:
    try:
        req = urllib.request.Request(
            RELEASES_LATEST_URL,
            headers={"Accept": "application/vnd.github+json", "User-Agent": f"HINA/{APP_VERSION}"},
        )
        with urllib.request.urlopen(req, timeout=6) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        latest_tag = str(data.get("tag_name") or "").strip()
        assets = data.get("assets") or []
        exe_url = ""
        for a in assets:
            if str(a.get("name") or "").lower().endswith(".exe"):
                exe_url = a.get("browser_download_url", "")
                break
        is_newer = _parse_ver(latest_tag) > _parse_ver(APP_VERSION)
        return {
            "ok": True,
            "current_version": APP_VERSION,
            "latest_version": latest_tag.lstrip("vV") or APP_VERSION,
            "tag": latest_tag,
            "update_available": is_newer,
            "release_url": data.get("html_url", f"https://github.com/{GITHUB_REPO}/releases"),
            "download_url": exe_url,
            "notes": (data.get("body") or "")[:900],
            "frozen": bool(getattr(sys, "frozen", False)),
        }
    except Exception as exc:
        return {
            "ok": False,
            "current_version": APP_VERSION,
            "latest_version": APP_VERSION,
            "update_available": False,
            "error": str(exc),
        }


def download_and_stage_update(download_url: str) -> dict:
    if not download_url or not download_url.startswith("https://github.com/"):
        return {"ok": False, "error": "Invalid release asset URL."}
    if not getattr(sys, "frozen", False):
        return {
            "ok": False,
            "error": "Auto-swap updater only applies to packaged HINA.exe builds (use `git pull` in dev mode).",
        }
    cur_exe = os.path.abspath(sys.executable)
    tmp_dir = tempfile.mkdtemp(prefix="hina_upd_")
    new_exe = os.path.join(tmp_dir, "HINA_new.exe")
    bat_path = os.path.join(tmp_dir, "apply_hina_update.bat")

    req = urllib.request.Request(download_url, headers={"User-Agent": f"HINA/{APP_VERSION}"})
    with urllib.request.urlopen(req, timeout=90) as resp, open(new_exe, "wb") as out:
        while True:
            chunk = resp.read(65536)
            if not chunk:
                break
            out.write(chunk)

    bat = (
        "@echo off\r\n"
        "timeout /t 2 /nobreak >nul\r\n"
        f'move /y "{new_exe}" "{cur_exe}" >nul\r\n'
        f'start "" "{cur_exe}"\r\n'
        "del \"%~f0\"\r\n"
    )
    with open(bat_path, "w", encoding="utf-8") as f:
        f.write(bat)
    subprocess.Popen(["cmd.exe", "/c", bat_path], creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    return {"ok": True, "restarting": True, "target": cur_exe}
