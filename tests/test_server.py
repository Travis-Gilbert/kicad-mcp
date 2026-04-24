import pytest

pcbnew = pytest.importorskip("pcbnew")


def test_read_board_smoke(sample_board_path):
    from src.tools.kicad_ops import kicad_read_board

    summary = kicad_read_board(sample_board_path)
    assert summary.component_count > 0
    assert summary.layer_count >= 2
