"""KiCad API facade. SWIG pcbnew + kicad-cli + sexpdata.

All tool modules import from this facade. Never `import pcbnew` directly
from tool modules; routing SWIG calls through here lets the 11.0 migration
swap SWIG for IPC without touching any tool file.
"""
from __future__ import annotations

from pathlib import Path


def _import_pcbnew():
    import pcbnew

    return pcbnew


def read_board(path: str) -> dict:
    p = Path(path)
    if not p.exists():
        raise FileNotFoundError(f"Board not found: {path}")
    pcbnew = _import_pcbnew()
    board = pcbnew.LoadBoard(str(p))
    components = list(board.GetFootprints())
    nets = list(board.GetNetsByNetcode().values())
    layers = [board.GetLayerName(i) for i in range(board.GetCopperLayerCount())]
    stackup = [{"name": n, "index": i} for i, n in enumerate(layers)]
    return {
        "path": str(p),
        "component_count": len(components),
        "net_count": len(nets),
        "layer_count": board.GetCopperLayerCount(),
        "stackup": stackup,
    }
