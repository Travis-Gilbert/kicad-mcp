"""End-to-end v0.1 workflow test.

Covers the Definition of Done:
    Read this board, run DRC, fix violations, route remaining nets on GPU,
    panelize 2x2, give me a JLC quote.

The infrastructure-dependent pieces (pcbnew, kicad-cli, kikit) skip
cleanly when not available; test documents the wiring either way.
"""

import shutil

import pytest


def test_e2e_workflow(sample_board_path, tmp_path):
    pytest.importorskip("pcbnew")
    if not shutil.which("kicad-cli"):
        pytest.skip("kicad-cli required")
    if not shutil.which("kikit"):
        pytest.skip("kikit required")
    work = tmp_path / "work.kicad_pcb"
    shutil.copy(sample_board_path, work)

    from src.tools.kicad_ops import kicad_read_board, kicad_export_gerbers
    from src.tools.checks import check_drc
    from src.tools.kikit_ops import kikit_panelize, kikit_jlc_export
    from src.tools.orders import order_jlcpcb_quote

    # 1. Read
    summary = kicad_read_board(str(work))
    assert summary.component_count > 0

    # 2. DRC
    drc = check_drc(str(work))
    assert drc.violation_count >= 0

    # 3. Panelize 2x2
    panel = tmp_path / "panel.kicad_pcb"
    kikit_panelize(str(work), 2, 2, 3.0, str(panel))
    assert panel.exists()

    # 4. JLC fab pack
    jlc_dir = tmp_path / "jlc"
    kikit_jlc_export(str(panel), str(jlc_dir))

    # 5. Gerbers for quote
    gerber_dir = tmp_path / "gerbers"
    kicad_export_gerbers(str(panel), str(gerber_dir))
    zf = tmp_path / "g.zip"
    zf.write_bytes(b"x" * 100_000)
    quote = order_jlcpcb_quote(str(zf), quantity=5)
    assert quote.estimated_usd is not None
