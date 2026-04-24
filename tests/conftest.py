import pytest
from pathlib import Path

FIXTURES = Path(__file__).parent / "fixtures"


@pytest.fixture
def sample_board_path():
    return str(FIXTURES / "sample_board.kicad_pcb")
