"""Compute SHA-256 and MD5 checksums for a local file. Args: path."""
import hashlib
import os

TOOL_NAME = "file_hash"
TOOL_DESCRIPTION = "Compute SHA-256 and MD5 hashes + byte size of a file (args: path)."


def run(args: dict) -> str:
    path = (args.get("path") or "").strip()
    if not path or not os.path.isfile(path):
        return f"Error: file not found: {path}"
    sha = hashlib.sha256()
    md5 = hashlib.md5()
    size = 0
    with open(path, "rb") as f:
        while True:
            chunk = f.read(65536)
            if not chunk:
                break
            size += len(chunk)
            sha.update(chunk)
            md5.update(chunk)
    return f"File: {path}\nSize: {size} bytes\nSHA256: {sha.hexdigest()}\nMD5: {md5.hexdigest()}"
