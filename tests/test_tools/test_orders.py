import pytest


def test_quote_heuristic(tmp_path, monkeypatch):
    monkeypatch.delenv("JLCPCB_API_KEY", raising=False)
    zf = tmp_path / "g.zip"
    zf.write_bytes(b"x" * 50_000)
    from src.tools.orders import order_jlcpcb_quote

    res = order_jlcpcb_quote(str(zf), quantity=5)
    assert res.estimated_usd is not None
    assert res.quantity == 5
    assert "heuristic" in res.notes


def test_submit_dry_run_default(tmp_path):
    zf = tmp_path / "g.zip"
    zf.write_bytes(b"x" * 1000)
    from src.tools.orders import order_jlcpcb_submit

    res = order_jlcpcb_submit(
        str(zf), {"layers": 2}, {"name": "T", "line1": "1 Main"}
    )
    assert res.mode == "dry-run"
    assert res.order_id is None


def test_submit_requires_api_key_when_confirmed(tmp_path, monkeypatch):
    monkeypatch.delenv("JLCPCB_API_KEY", raising=False)
    zf = tmp_path / "g.zip"
    zf.write_bytes(b"x" * 1000)
    from src.tools.orders import order_jlcpcb_submit

    with pytest.raises(RuntimeError, match="JLCPCB_API_KEY"):
        order_jlcpcb_submit(str(zf), {}, {}, confirm=True)
