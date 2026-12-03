import json
import os
import threading
import time
import urllib.request
import uuid


class TelegramBridge:
    """Optional stdlib-only Telegram Bot long-poller to control Body from anywhere."""

    def __init__(self, on_command_fn, on_log_fn):
        self.on_command = on_command_fn
        self.on_log = on_log_fn
        self.token: str = ""
        self.chat_id: str = ""
        self.running: bool = False
        self._offset: int = 0
        self._thread: threading.Thread | None = None

    def configure(self, token: str, chat_id: str):
        self.token = token.strip()
        self.chat_id = str(chat_id).strip()
        if self.token and self.chat_id and not self.running:
            self.start()
        elif (not self.token or not self.chat_id) and self.running:
            self.running = False

    def start(self):
        if self.running or not self.token or not self.chat_id:
            return
        self.running = True
        self._thread = threading.Thread(target=self._poll_loop, daemon=True)
        self._thread.start()
        self.on_log("TELEGRAM", "Bot poller started (mobile data remote active).")

    def send_message(self, text: str):
        if not self.token or not self.chat_id or not text:
            return
        try:
            url = f"https://api.telegram.org/bot{self.token}/sendMessage"
            payload = json.dumps({
                "chat_id": self.chat_id,
                "text": text[:3900],
            }).encode("utf-8")
            req = urllib.request.Request(
                url, data=payload, headers={"Content-Type": "application/json"}
            )
            urllib.request.urlopen(req, timeout=10).read()
        except Exception:
            pass

    def send_photo(self, image_path: str, caption: str = ""):
        if not self.token or not self.chat_id or not os.path.isfile(image_path):
            return
        try:
            boundary = uuid.uuid4().hex
            with open(image_path, "rb") as f:
                img_bytes = f.read()
            parts = []
            parts.append(
                f"--{boundary}\r\nContent-Disposition: form-data; name=\"chat_id\"\r\n\r\n{self.chat_id}\r\n".encode()
            )
            if caption:
                parts.append(
                    f"--{boundary}\r\nContent-Disposition: form-data; name=\"caption\"\r\n\r\n{caption[:900]}\r\n".encode()
                )
            parts.append(
                f"--{boundary}\r\nContent-Disposition: form-data; name=\"photo\"; filename=\"{os.path.basename(image_path)}\"\r\nContent-Type: image/png\r\n\r\n".encode()
                + img_bytes
                + f"\r\n--{boundary}--\r\n".encode()
            )
            body = b"".join(parts)
            url = f"https://api.telegram.org/bot{self.token}/sendPhoto"
            req = urllib.request.Request(
                url,
                data=body,
                headers={"Content-Type": f"multipart/form-data; boundary={boundary}"},
            )
            urllib.request.urlopen(req, timeout=20).read()
        except Exception:
            pass

    def _poll_loop(self):
        while self.running and self.token and self.chat_id:
            try:
                url = (
                    f"https://api.telegram.org/bot{self.token}/getUpdates"
                    f"?timeout=20&offset={self._offset}"
                )
                raw = urllib.request.urlopen(url, timeout=25).read().decode("utf-8")
                data = json.loads(raw)
                if not data.get("ok"):
                    time.sleep(3)
                    continue
                for upd in data.get("result", []):
                    self._offset = upd["update_id"] + 1
                    msg = upd.get("message") or {}
                    sender_id = str((msg.get("chat") or {}).get("id", ""))
                    text = (msg.get("text") or "").strip()
                    if sender_id != self.chat_id or not text:
                        continue
                    self.on_log("TELEGRAM_IN", text)
                    self.send_message(f"Running: {text}")
                    self.on_command(text)
            except Exception:
                time.sleep(3)
