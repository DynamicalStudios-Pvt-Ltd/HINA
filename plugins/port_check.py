"""Check whether a local/remote TCP port is reachable or list listening ports. Args: host, port."""
import socket

TOOL_NAME = "port_check"
TOOL_DESCRIPTION = "Check TCP port availability on host:port (args: host='127.0.0.1', port=8080)."


def run(args: dict) -> str:
    host = (args.get("host") or "127.0.0.1").strip()
    try:
        port = int(args.get("port") or 80)
    except (TypeError, ValueError):
        return "Error: invalid 'port' integer."
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.settimeout(1.8)
        code = s.connect_ex((host, port))
    status = "OPEN (listening)" if code == 0 else f"CLOSED / unreachable (code={code})"
    return f"{host}:{port} -> {status}"
