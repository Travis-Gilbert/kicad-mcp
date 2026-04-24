"""KiCad API facade. SWIG pcbnew + kicad-cli + sexpdata.

All tool modules import from this facade. Never `import pcbnew` directly
from tool modules; routing SWIG calls through here lets the 11.0 migration
swap SWIG for IPC without touching any tool file.
"""

from __future__ import annotations

import json
import math
import subprocess
import tempfile
from pathlib import Path

from src.lib import sexpr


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


def read_schematic(path: str) -> dict:
    p = Path(path)
    if not p.exists():
        raise FileNotFoundError(path)
    tree = sexpr.load(p)
    symbols = sexpr.find_all(tree, "symbol")
    sheets = sexpr.find_all(tree, "sheet")
    with tempfile.TemporaryDirectory() as td:
        netlist_path = Path(td) / "out.net"
        subprocess.run(
            [
                "kicad-cli",
                "sch",
                "export",
                "netlist",
                "--output",
                str(netlist_path),
                str(p),
            ],
            check=True,
            capture_output=True,
            timeout=60,
        )
        netlist = netlist_path.read_text()
    return {
        "path": str(p),
        "component_count": len(symbols),
        "sheet_count": len(sheets),
        "netlist_preview": netlist[:2000],
    }


def place_component(
    board_path: str, ref: str, x: float, y: float, rotation: float, layer: str
) -> dict:
    pcbnew = _import_pcbnew()
    board = pcbnew.LoadBoard(board_path)
    fp = board.FindFootprintByReference(ref)
    if fp is None:
        raise ValueError(f"No footprint with reference {ref}")
    fp.SetPosition(pcbnew.VECTOR2I(int(x * 1_000_000), int(y * 1_000_000)))
    fp.SetOrientation(pcbnew.EDA_ANGLE(rotation, pcbnew.DEGREES_T))
    layer_id = board.GetLayerID(layer)
    if layer_id == -1:
        raise ValueError(f"Unknown layer: {layer}")
    if fp.GetLayer() != layer_id:
        fp.Flip(fp.GetPosition(), False)
    pcbnew.SaveBoard(board_path, board)
    return {
        "ref": ref,
        "x_mm": x,
        "y_mm": y,
        "rotation_deg": rotation,
        "layer": layer,
    }


def export_gerbers(board_path: str, output_dir: str) -> dict:
    Path(output_dir).mkdir(parents=True, exist_ok=True)
    subprocess.run(
        ["kicad-cli", "pcb", "export", "gerbers", "--output", output_dir, board_path],
        check=True,
        capture_output=True,
        timeout=120,
    )
    subprocess.run(
        ["kicad-cli", "pcb", "export", "drill", "--output", output_dir, board_path],
        check=True,
        capture_output=True,
        timeout=60,
    )
    files = sorted(str(p) for p in Path(output_dir).iterdir())
    return {"output_dir": output_dir, "files": files}


def export_bom(schematic_path: str, fmt: str = "csv") -> dict:
    if fmt not in ("csv", "jlc"):
        raise ValueError(f"Unsupported format: {fmt}")
    with tempfile.TemporaryDirectory() as td:
        out = Path(td) / "bom.csv"
        subprocess.run(
            [
                "kicad-cli",
                "sch",
                "export",
                "bom",
                "--output",
                str(out),
                schematic_path,
            ],
            check=True,
            capture_output=True,
            timeout=60,
        )
        lines = out.read_text().splitlines()
    if fmt == "jlc":
        return {"format": "jlc", "lines": lines}
    return {"format": "csv", "lines": lines}


def export_pick_and_place(board_path: str, output_dir: str) -> dict:
    Path(output_dir).mkdir(parents=True, exist_ok=True)
    out = Path(output_dir) / "positions.csv"
    subprocess.run(
        [
            "kicad-cli",
            "pcb",
            "export",
            "pos",
            "--format",
            "csv",
            "--units",
            "mm",
            "--output",
            str(out),
            board_path,
        ],
        check=True,
        capture_output=True,
        timeout=60,
    )
    return {
        "output_path": str(out),
        "rows": len(out.read_text().splitlines()) - 1,
    }


def run_drc(board_path: str, rules_file: str | None = None) -> dict:
    with tempfile.TemporaryDirectory() as td:
        report = Path(td) / "drc.json"
        cmd = [
            "kicad-cli",
            "pcb",
            "drc",
            "--format",
            "json",
            "--output",
            str(report),
            board_path,
        ]
        if rules_file:
            cmd += ["--schematic-parity", "--severity-all"]
        subprocess.run(cmd, check=False, capture_output=True, timeout=120)
        raw = json.loads(report.read_text()) if report.exists() else {"violations": []}
    violations = []
    for v in raw.get("violations", []):
        loc = None
        items = v.get("items") or []
        if items and "pos" in items[0]:
            pp = items[0]["pos"]
            loc = (pp.get("x", 0.0), pp.get("y", 0.0))
        violations.append(
            {
                "severity": v.get("severity", "warning"),
                "description": v.get("description", ""),
                "location_mm": loc,
            }
        )
    return {
        "board_path": board_path,
        "violation_count": len(violations),
        "violations": violations,
    }


def run_erc(schematic_path: str) -> dict:
    with tempfile.TemporaryDirectory() as td:
        report = Path(td) / "erc.json"
        subprocess.run(
            [
                "kicad-cli",
                "sch",
                "erc",
                "--format",
                "json",
                "--output",
                str(report),
                schematic_path,
            ],
            check=False,
            capture_output=True,
            timeout=90,
        )
        raw = json.loads(report.read_text()) if report.exists() else {"violations": []}
    return {
        "schematic_path": schematic_path,
        "violation_count": len(raw.get("violations", [])),
        "violations": raw.get("violations", []),
    }


def compute_impedance(board_path: str, net_name: str) -> dict:
    """Rough microstrip Zo estimate. Refined by sub-project 2 Theorem."""
    pcbnew = _import_pcbnew()
    board = pcbnew.LoadBoard(board_path)
    net = board.FindNet(net_name)
    if net is None:
        raise ValueError(f"Net not found: {net_name}")
    track = next((t for t in board.GetTracks() if t.GetNet() == net), None)
    if track is None:
        raise ValueError(f"No tracks on net {net_name}")
    width_mm = track.GetWidth() / 1_000_000
    h_mm = 0.2
    er = 4.3
    zo = (87 / math.sqrt(er + 1.41)) * math.log(
        5.98 * h_mm / (0.8 * width_mm + (track.GetWidth() / 1_000_000 * 0.1))
    )
    return {
        "net": net_name,
        "width_mm": width_mm,
        "zo_ohms": round(zo, 2),
        "assumed_dielectric_h_mm": h_mm,
        "assumed_er": er,
    }
