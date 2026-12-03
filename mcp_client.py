"""Lightweight Model Context Protocol (MCP) Client for HINA (stdio & HTTP JSON-RPC 2.0)."""
import json
import os
import subprocess
import threading
import urllib.request


import memory_store


def _mcp_config_path() -> str:
    return os.path.join(memory_store.DATA_DIR, "mcp_servers.json")


def _ensure_data_dir():
    os.makedirs(memory_store.DATA_DIR, exist_ok=True)


def load_servers() -> list[dict]:
    cfg_path = _mcp_config_path()
    if not os.path.isfile(cfg_path):
        return []
    try:
        with open(cfg_path, "r", encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, list) else []
    except Exception:
        return []


def save_servers(servers: list[dict]):
    _ensure_data_dir()
    with open(_mcp_config_path(), "w", encoding="utf-8") as f:
        json.dump(servers, f, indent=2)


def add_or_update_server(entry: dict) -> list[dict]:
    name = (entry.get("name") or "").strip()
    if not name:
        raise ValueError("Server name is required.")
    norm = {
        "name": name,
        "command": (entry.get("command") or "").strip(),
        "args": entry.get("args") if isinstance(entry.get("args"), list) else [],
        "url": (entry.get("url") or "").strip(),
        "env": entry.get("env") if isinstance(entry.get("env"), dict) else {},
        "enabled": bool(entry.get("enabled", True)),
    }
    servers = [s for s in load_servers() if s.get("name") != name]
    servers.append(norm)
    save_servers(servers)
    return servers


def remove_server(name: str) -> list[dict]:
    servers = [s for s in load_servers() if s.get("name") != name]
    save_servers(servers)
    return servers


class _StdioMcpSession:
    def __init__(self, cfg: dict):
        self.cfg = cfg
        self.lock = threading.Lock()
        self.proc = None
        self._req_id = 0
        self._tools_cache: list[dict] = []

    def _next_id(self) -> int:
        self._req_id += 1
        return self._req_id

    def _ensure_started(self):
        if self.proc and self.proc.poll() is None:
            return
        cmd = [self.cfg["command"]] + list(self.cfg.get("args") or [])
        env = os.environ.copy()
        for k, v in (self.cfg.get("env") or {}).items():
            env[str(k)] = str(v)
        creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
        self.proc = subprocess.Popen(
            cmd,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            env=env,
            creationflags=creationflags,
        )
        self._rpc(
            "initialize",
            {
                "protocolVersion": "2024-11-05",
                "capabilities": {},
                "clientInfo": {"name": "HINA", "version": "2.0.0"},
            },
        )
        self._send_notification("notifications/initialized", {})

    def _write_msg(self, payload: dict):
        line = (json.dumps(payload) + "\n").encode("utf-8")
        self.proc.stdin.write(line)
        self.proc.stdin.flush()

    def _read_msg(self, timeout: float = 15.0) -> dict:
        deadline = [None]
        out = [None]
        err = [None]

        def reader():
            try:
                while True:
                    raw = self.proc.stdout.readline()
                    if not raw:
                        err[0] = "MCP stdio EOF"
                        return
                    text = raw.decode("utf-8", errors="replace").strip()
                    if not text:
                        continue
                    if text.lower().startswith("content-length:"):
                        n = int(text.split(":", 1)[1].strip())
                        while True:
                            hdr = self.proc.stdout.readline()
                            if not hdr or not hdr.strip():
                                break
                        body = self.proc.stdout.read(n).decode("utf-8", errors="replace")
                        out[0] = json.loads(body)
                        return
                    if text.startswith("{"):
                        out[0] = json.loads(text)
                        return
            except Exception as exc:
                err[0] = str(exc)

        t = threading.Thread(target=reader, daemon=True)
        t.start()
        t.join(timeout=timeout)
        if t.is_alive():
            raise TimeoutError("MCP server response timed out")
        if err[0]:
            raise RuntimeError(err[0])
        return out[0] or {}

    def _send_notification(self, method: str, params: dict):
        self._write_msg({"jsonrpc": "2.0", "method": method, "params": params})

    def _rpc(self, method: str, params: dict, timeout: float = 15.0) -> dict:
        rid = self._next_id()
        self._write_msg({"jsonrpc": "2.0", "id": rid, "method": method, "params": params})
        for _ in range(12):
            msg = self._read_msg(timeout=timeout)
            if msg.get("id") == rid:
                if "error" in msg:
                    raise RuntimeError(str(msg["error"]))
                return msg.get("result") or {}
        raise RuntimeError(f"MCP missing response for id={rid}")

    def list_tools(self, refresh: bool = False) -> list[dict]:
        with self.lock:
            self._ensure_started()
            if refresh or not self._tools_cache:
                res = self._rpc("tools/list", {})
                self._tools_cache = res.get("tools") or []
            return list(self._tools_cache)

    def call_tool(self, tool_name: str, arguments: dict) -> str:
        with self.lock:
            self._ensure_started()
            res = self._rpc("tools/call", {"name": tool_name, "arguments": arguments or {}}, timeout=30.0)
            parts = []
            for block in res.get("content") or []:
                if isinstance(block, dict):
                    parts.append(str(block.get("text") or json.dumps(block)))
                else:
                    parts.append(str(block))
            if parts:
                return "\n".join(parts)[:4500]
            return json.dumps(res)[:4500]

    def close(self):
        with self.lock:
            if self.proc and self.proc.poll() is None:
                try:
                    self.proc.terminate()
                except Exception:
                    pass
            self.proc = None


class McpManager:
    """Manages connected MCP stdio / HTTP JSON-RPC servers cleanly."""

    def __init__(self):
        self._lock = threading.Lock()
        self._sessions: dict[str, _StdioMcpSession] = {}

    def invalidate(self, server_name: str | None = None):
        with self._lock:
            if server_name:
                sess = self._sessions.pop(server_name, None)
                if sess:
                    sess.close()
            else:
                for sess in self._sessions.values():
                    sess.close()
                self._sessions.clear()

    def _http_rpc(self, url: str, method: str, params: dict) -> dict:
        payload = json.dumps({"jsonrpc": "2.0", "id": 1, "method": method, "params": params}).encode("utf-8")
        req = urllib.request.Request(url, data=payload, headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=20) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        if "error" in data:
            raise RuntimeError(str(data["error"]))
        return data.get("result") or {}

    def _get_cfg(self, server_name: str) -> dict | None:
        for s in load_servers():
            if s.get("name") == server_name and s.get("enabled", True):
                return s
        return None

    def list_tools(self, server_name: str = "") -> list[dict]:
        configs = [self._get_cfg(server_name)] if server_name else [s for s in load_servers() if s.get("enabled", True)]
        all_tools = []
        for cfg in configs:
            if not cfg:
                continue
            name = cfg["name"]
            if cfg.get("url"):
                res = self._http_rpc(cfg["url"], "tools/list", {})
                tools = res.get("tools") or []
            elif cfg.get("command"):
                with self._lock:
                    sess = self._sessions.get(name)
                    if not sess:
                        sess = _StdioMcpSession(cfg)
                        self._sessions[name] = sess
                tools = sess.list_tools(refresh=True)
            else:
                tools = []
            for t in tools:
                all_tools.append({"server": name, "name": t.get("name", ""), "description": t.get("description", "")})
        return all_tools

    def call_tool(self, server_name: str, tool_name: str, arguments: dict) -> str:
        cfg = self._get_cfg(server_name)
        if not cfg:
            # Auto-find server providing this tool if omitted
            if not server_name and tool_name:
                for item in self.list_tools():
                    if item["name"] == tool_name:
                        return self.call_tool(item["server"], tool_name, arguments)
            return f"Error: MCP server '{server_name}' not found or disabled."
        if cfg.get("url"):
            res = self._http_rpc(cfg["url"], "tools/call", {"name": tool_name, "arguments": arguments or {}})
            return json.dumps(res)[:4500]
        with self._lock:
            sess = self._sessions.get(server_name)
            if not sess:
                sess = _StdioMcpSession(cfg)
                self._sessions[server_name] = sess
        return sess.call_tool(tool_name, arguments)

    def get_prompt_summary(self) -> str:
        enabled = [s for s in load_servers() if s.get("enabled", True)]
        if not enabled:
            return ""
        names = ", ".join(s["name"] for s in enabled)
        return f"Connected MCP Servers ({names}): call `mcp_list_tools` or `mcp_call_tool` (args: server, tool_name, arguments)."
