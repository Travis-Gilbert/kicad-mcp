import os

import pytest


def test_freerouting_writes_output(sample_board_path, tmp_path):
    if not os.path.exists("/opt/freerouting/freerouting-executable.jar"):
        pytest.skip("Freerouting not installed")
    import shutil

    work = tmp_path / "w.kicad_pcb"
    shutil.copy(sample_board_path, work)
    from src.tools.routing import route_freerouting

    res = route_freerouting(str(work), passes=2)
    assert res.output_path.endswith(".routed.kicad_pcb")


def test_ortho_rejects_backplane_without_confirm(tmp_path):
    big = tmp_path / "big.kicad_pcb"
    big.write_bytes(b"x" * (31 * 1_000_000))
    from src.tools.routing import route_ortho

    with pytest.raises(RuntimeError, match="backplane-class"):
        route_ortho(str(big), confirm_large_job=False)


def test_ortho_file_not_found():
    from src.tools.routing import route_ortho

    with pytest.raises(FileNotFoundError):
        route_ortho("/nonexistent.kicad_pcb")
