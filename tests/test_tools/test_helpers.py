import pytest


def test_review_decoupling_smoke(sample_board_path):
    pytest.importorskip("pcbnew")
    from src.tools.helpers import review_decoupling

    rep = review_decoupling(sample_board_path)
    assert rep.board_path == sample_board_path
    assert isinstance(rep.findings, list)


def test_pin_assignment_rp2040():
    from src.tools.helpers import suggest_pin_assignment

    res = suggest_pin_assignment("RP2040", ["uart_tx", "uart_rx", "unknown_fn"])
    assert len(res.assignments) == 2
    assert "unknown_fn" in res.unassigned


def test_pin_assignment_unknown_mcu():
    from src.tools.helpers import suggest_pin_assignment

    res = suggest_pin_assignment("STM32F042", ["uart_tx"])
    assert res.assignments == []
    assert res.unassigned == ["uart_tx"]
