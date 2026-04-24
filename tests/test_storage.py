import pytest
from src.lib.storage import resolve, write_bytes, read_bytes, StorageError


def test_resolve_within_root(tmp_path, monkeypatch):
    monkeypatch.setenv("RAILWAY_VOLUME_MOUNT_PATH", str(tmp_path))
    p = resolve("boards/foo.kicad_pcb")
    assert str(p).startswith(str(tmp_path))


def test_resolve_rejects_traversal(tmp_path, monkeypatch):
    monkeypatch.setenv("RAILWAY_VOLUME_MOUNT_PATH", str(tmp_path))
    with pytest.raises(StorageError):
        resolve("../../../etc/passwd")


def test_write_read_roundtrip(tmp_path, monkeypatch):
    monkeypatch.setenv("RAILWAY_VOLUME_MOUNT_PATH", str(tmp_path))
    write_bytes("x/y.bin", b"hello")
    assert read_bytes("x/y.bin") == b"hello"
