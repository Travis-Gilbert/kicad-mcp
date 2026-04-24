import os
from unittest.mock import patch

import pytest

from src.lib import octopart


@pytest.fixture(autouse=True)
def _reset_nexar_singleton():
    octopart.reset_client_for_testing()
    yield
    octopart.reset_client_for_testing()


def test_parts_search_mock():
    mock_data = {
        "supSearch": {
            "results": [
                {
                    "part": {
                        "mpn": "LM317",
                        "manufacturer": {"name": "TI"},
                        "shortDescription": "LDO",
                        "bestDatasheet": {"url": "http://x"},
                    }
                }
            ]
        }
    }
    with (
        patch("src.lib.octopart.NexarClient.query", return_value=mock_data),
        patch.dict(os.environ, {"NEXAR_CLIENT_ID": "x", "NEXAR_CLIENT_SECRET": "y"}),
    ):
        from src.tools.parts import parts_search

        res = parts_search("LM317")
        assert res.hits[0].mpn == "LM317"


def test_stock_filter():
    mock = {
        "supSearchMpn": {
            "results": [
                {
                    "part": {
                        "sellers": [
                            {
                                "company": {"name": "Digi-Key"},
                                "offers": [{"inventoryLevel": 100, "moq": 1}],
                            },
                            {
                                "company": {"name": "Mouser"},
                                "offers": [{"inventoryLevel": 50, "moq": 1}],
                            },
                        ]
                    }
                }
            ]
        }
    }
    with (
        patch("src.lib.octopart.NexarClient.query", return_value=mock),
        patch.dict(os.environ, {"NEXAR_CLIENT_ID": "x", "NEXAR_CLIENT_SECRET": "y"}),
    ):
        from src.tools.parts import parts_check_stock

        res = parts_check_stock("LM317", distributors=["digi-key"])
        assert len(res.stock) == 1
        assert res.stock[0].distributor == "Digi-Key"


def test_bom_cost_sums():
    mock = {
        "supSearchMpn": {
            "results": [
                {
                    "part": {
                        "sellers": [
                            {
                                "offers": [
                                    {
                                        "prices": [
                                            {
                                                "price": 0.10,
                                                "currency": "USD",
                                                "quantity": 100,
                                            }
                                        ]
                                    }
                                ]
                            }
                        ]
                    }
                }
            ]
        }
    }
    with (
        patch("src.lib.octopart.NexarClient.query", return_value=mock),
        patch.dict(os.environ, {"NEXAR_CLIENT_ID": "x", "NEXAR_CLIENT_SECRET": "y"}),
    ):
        from src.tools.parts import parts_bom_cost

        res = parts_bom_cost([{"mpn": "R1", "qty_per_board": 10}], quantities=5)
        assert res.lines[0].quantity == 50
        assert res.total_usd == 5.0


def test_jlc_basic_filter_split():
    from src.tools.parts import parts_jlc_basic_filter

    bom = [
        {"mpn": "R1", "manufacturer": "Yageo"},
        {"mpn": "U1", "manufacturer": "Analog Devices"},
    ]
    res = parts_jlc_basic_filter(bom)
    assert res.basic_count == 1
    assert res.basic_lines[0]["mpn"] == "R1"
