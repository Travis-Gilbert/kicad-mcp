import pytest


def test_read_board_file_not_found():
    from src.lib.kicad_client import read_board

    with pytest.raises(FileNotFoundError):
        read_board("/nonexistent.kicad_pcb")


def test_read_schematic_file_not_found():
    from src.lib.kicad_client import read_schematic

    with pytest.raises(FileNotFoundError):
        read_schematic("/nonexistent.kicad_sch")


def test_read_board_returns_layers(sample_board_path):
    pytest.importorskip("pcbnew")
    from src.lib.kicad_client import read_board

    out = read_board(sample_board_path)
    assert out["layer_count"] >= 2
    assert len(out["stackup"]) == out["layer_count"]
