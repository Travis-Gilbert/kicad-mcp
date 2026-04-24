import pytest
from starlette.testclient import TestClient


def test_read_board_smoke(sample_board_path):
    pytest.importorskip("pcbnew")
    from src.tools.kicad_ops import kicad_read_board

    summary = kicad_read_board(sample_board_path)
    assert summary.component_count > 0
    assert summary.layer_count >= 2


def test_health_endpoint():
    from src.server import app

    client = TestClient(app)
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"
    assert resp.json()["version"].startswith("0.1.0")


def test_all_expected_tools_registered():
    import asyncio
    from src.server import mcp

    tools = asyncio.run(mcp.list_tools())
    names = {t.name for t in tools}
    expected = {
        "kicad_read_board",
        "kicad_read_schematic",
        "kicad_place_component",
        "kicad_export_gerbers",
        "kicad_export_bom",
        "kicad_export_pick_and_place",
        "upload_board",
        "download_artifact",
        "check_drc",
        "check_erc",
        "check_impedance",
        "route_ortho",
        "route_freerouting",
        "parts_search",
        "parts_check_stock",
        "parts_bom_cost",
        "parts_jlc_basic_filter",
        "kikit_panelize",
        "kikit_present",
        "kikit_jlc_export",
        "order_jlcpcb_quote",
        "order_jlcpcb_submit",
        "review_decoupling",
        "suggest_pin_assignment",
    }
    missing = expected - names
    assert not missing, f"Missing tools: {missing}"
    # theseus_* explicitly omitted in v0.1 (ADR 0006)
    theseus_tools = {n for n in names if n.startswith("theseus_")}
    assert not theseus_tools, f"v0.1 must not register theseus_*: {theseus_tools}"
