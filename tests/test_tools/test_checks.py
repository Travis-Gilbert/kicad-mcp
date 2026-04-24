import pytest


def test_drc_returns_structured(sample_board_path):
    pytest.importorskip("pcbnew")
    import shutil

    if not shutil.which("kicad-cli"):
        pytest.skip("kicad-cli required")
    from src.tools.checks import check_drc

    res = check_drc(sample_board_path)
    assert res.board_path == sample_board_path
    assert isinstance(res.violation_count, int)


def test_erc_empty_sch(tmp_path):
    import shutil
    import subprocess

    if not shutil.which("kicad-cli"):
        pytest.skip("kicad-cli required")
    sch = tmp_path / "t.kicad_sch"
    subprocess.run(["kicad-cli", "sch", "new", "--output", str(sch)], check=True)
    from src.tools.checks import check_erc

    res = check_erc(str(sch))
    assert res.schematic_path == str(sch)


def test_impedance_smoke(sample_board_path):
    pcbnew = pytest.importorskip("pcbnew")
    board = pcbnew.LoadBoard(sample_board_path)
    net = next(
        (n.GetNetname() for n in board.GetNetsByNetcode().values() if n.GetNetname()),
        None,
    )
    if not net:
        pytest.skip("no nets")
    from src.tools.checks import check_impedance

    res = check_impedance(sample_board_path, net)
    assert res.zo_ohms > 0
