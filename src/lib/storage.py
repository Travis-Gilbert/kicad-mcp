from __future__ import annotations

import os
from pathlib import Path


class StorageError(ValueError):
    pass


def _root() -> Path:
    return Path(os.getenv("RAILWAY_VOLUME_MOUNT_PATH", "/tmp/kicad-mcp-data"))


def resolve(path: str) -> Path:
    root = _root()
    root.mkdir(parents=True, exist_ok=True)
    if Path(path).is_absolute():
        p = Path(path)
    else:
        p = root / path
    resolved = p.resolve()
    try:
        resolved.relative_to(root.resolve())
    except ValueError:
        raise StorageError(f"Path escapes volume root: {path}")
    return resolved


def write_bytes(rel_path: str, data: bytes) -> Path:
    p = resolve(rel_path)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(data)
    return p


def read_bytes(rel_path: str) -> bytes:
    return resolve(rel_path).read_bytes()
