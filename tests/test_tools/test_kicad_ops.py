import base64

import pytest


def test_upload_download_roundtrip(tmp_path, monkeypatch):
    monkeypatch.setenv("RAILWAY_VOLUME_MOUNT_PATH", str(tmp_path))
    from src.tools.kicad_ops import upload_board, download_artifact

    payload = b"hello board"
    up = upload_board("x.kicad_pcb", base64.b64encode(payload).decode())
    down = download_artifact(up.path)
    assert base64.b64decode(down.data_b64) == payload


def test_place_updates_position(sample_board_path, tmp_path):
    pcbnew = pytest.importorskip("pcbnew")
    import shutil

    target = tmp_path / "work.kicad_pcb"
    shutil.copy(sample_board_path, target)
    pre = pcbnew.LoadBoard(str(target))
    ref = pre.GetFootprints()[0].GetReference()
    from src.tools.kicad_ops import kicad_place_component

    res = kicad_place_component(str(target), ref, 50.0, 50.0, 90.0, "F.Cu")
    assert res.x_mm == 50.0


def test_export_gerbers_creates_files(sample_board_path, tmp_path):
    pytest.importorskip("pcbnew")
    import shutil

    if not shutil.which("kicad-cli"):
        pytest.skip("kicad-cli required")
    from src.tools.kicad_ops import kicad_export_gerbers

    res = kicad_export_gerbers(sample_board_path, str(tmp_path / "gerbers"))
    assert len(res.files) > 0


def test_export_bom_csv(tmp_path):
    import shutil
    import subprocess

    if not shutil.which("kicad-cli"):
        pytest.skip("kicad-cli required")
    sch = tmp_path / "t.kicad_sch"
    subprocess.run(["kicad-cli", "sch", "new", "--output", str(sch)], check=True)
    from src.tools.kicad_ops import kicad_export_bom

    res = kicad_export_bom(str(sch), "csv")
    assert res.format == "csv"


def test_export_pnp(sample_board_path, tmp_path):
    import shutil

    if not shutil.which("kicad-cli"):
        pytest.skip("kicad-cli required")
    from src.tools.kicad_ops import kicad_export_pick_and_place

    res = kicad_export_pick_and_place(sample_board_path, str(tmp_path))
    assert res.rows >= 0
