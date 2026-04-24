import pytest


def test_modal_app_importable():
    pytest.importorskip("modal")
    from src.modal_app import ortho_route

    assert ortho_route.app.name == "theseus-kicad-router"
