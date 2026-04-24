"""KiCad file ops. Every tool routes through `src.lib.kicad_client`."""
from __future__ import annotations

from pydantic import BaseModel

from src.server import mcp
from src.lib.kicad_client import read_board


class BoardSummary(BaseModel):
    path: str
    component_count: int
    net_count: int
    layer_count: int
    stackup: list[dict]


@mcp.tool()
def kicad_read_board(path: str) -> BoardSummary:
    """Read a .kicad_pcb and return parts, nets, layers, stackup."""
    data = read_board(path)
    return BoardSummary(**data)
