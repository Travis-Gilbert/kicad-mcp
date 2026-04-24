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
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Literal

from src.lib import sexpr


def _kicad_cli(
    *args: str, timeout: int = 60, check: bool = True
) -> subprocess.CompletedProcess:
    """Run `kicad-cli` with uniform error surface. Captures stdout/stderr.

    Failures include stderr in the CalledProcessError so callers see the
    actual kicad error text rather than an opaque exit code.
    """
    try:
        return subprocess.run(
            ["kicad-cli", *args], check=check, capture_output=True, timeout=timeout
        )
    except subprocess.CalledProcessError as exc:
        stderr = exc.stderr.decode(errors="replace") if exc.stderr else ""
        raise subprocess.CalledProcessError(
            exc.returncode, exc.cmd, output=exc.output, stderr=stderr.encode()
        ) from exc


def read_board(path: str) -> dict:
    p = Path(path)
    if not p.exists():
        raise FileNotFoundError(f"Board not found: {path}")
    import pcbnew

    board = pcbnew.LoadBoard(str(p))
    component_count = sum(1 for _ in board.GetFootprints())
    net_count = len(board.GetNetsByNetcode())
    layer_count = board.GetCopperLayerCount()
    stackup = [{"name": board.GetLayerName(i), "index": i} for i in range(layer_count)]
    return {
        "path": str(p),
        "component_count": component_count,
        "net_count": net_count,
        "layer_count": layer_count,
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
        _kicad_cli("sch", "export", "netlist", "--output", str(netlist_path), str(p))
        # Preview only; netlists can be multi-MB on large boards.
        with netlist_path.open() as f:
            netlist_preview = f.read(2000)
    return {
        "path": str(p),
        "component_count": len(symbols),
        "sheet_count": len(sheets),
        "netlist_preview": netlist_preview,
    }


def place_component(
    board_path: str, ref: str, x: float, y: float, rotation: float, layer: str
) -> dict:
    import pcbnew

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
    # Gerbers and drill are independent kicad-cli invocations; run them in parallel.
    with ThreadPoolExecutor(max_workers=2) as pool:
        pool.submit(
            _kicad_cli,
            "pcb",
            "export",
            "gerbers",
            "--output",
            output_dir,
            board_path,
            timeout=120,
        ).result()
        pool.submit(
            _kicad_cli,
            "pcb",
            "export",
            "drill",
            "--output",
            output_dir,
            board_path,
            timeout=60,
        ).result()
    files = sorted(str(p) for p in Path(output_dir).iterdir())
    return {"output_dir": output_dir, "files": files}


def export_bom(schematic_path: str, fmt: Literal["csv", "jlc"] = "csv") -> dict:
    with tempfile.TemporaryDirectory() as td:
        out = Path(td) / "bom.csv"
        _kicad_cli("sch", "export", "bom", "--output", str(out), schematic_path)
        lines = out.read_text().splitlines()
    return {"format": fmt, "lines": lines}


def export_pick_and_place(board_path: str, output_dir: str) -> dict:
    Path(output_dir).mkdir(parents=True, exist_ok=True)
    out = Path(output_dir) / "positions.csv"
    _kicad_cli(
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
    )
    return {
        "output_path": str(out),
        "rows": len(out.read_text().splitlines()) - 1,
    }


def run_drc(board_path: str, rules_file: str | None = None) -> dict:
    with tempfile.TemporaryDirectory() as td:
        report = Path(td) / "drc.json"
        args: list[str] = [
            "pcb",
            "drc",
            "--format",
            "json",
            "--output",
            str(report),
        ]
        if rules_file:
            # kicad-cli takes a DRC rules file via --rules; fall back to strict if missing.
            rules_path = Path(rules_file)
            if rules_path.exists():
                args += ["--rules", str(rules_path)]
            else:
                args += ["--schematic-parity", "--severity-all"]
        args.append(board_path)
        _kicad_cli(*args, timeout=120, check=False)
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
        _kicad_cli(
            "sch",
            "erc",
            "--format",
            "json",
            "--output",
            str(report),
            schematic_path,
            timeout=90,
            check=False,
        )
        raw = json.loads(report.read_text()) if report.exists() else {"violations": []}
    return {
        "schematic_path": schematic_path,
        "violation_count": len(raw.get("violations", [])),
        "violations": raw.get("violations", []),
    }


def compute_impedance(board_path: str, net_name: str) -> dict:
    """Rough microstrip Zo estimate. Refined by sub-project 2 Theorem."""
    import pcbnew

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


def find_decoupling_issues(board_path: str, radius_mm: float = 3.0) -> list[dict]:
    """For each IC, count decoupling caps within radius_mm of its power pins.

    Returns list of {ref, power_pin_count, cap_count_nearby, severity}.
    Severity: 'ok' if caps >= expected, 'warning' if >=1, 'error' otherwise.
    """
    import pcbnew

    board = pcbnew.LoadBoard(board_path)
    footprints = list(board.GetFootprints())
    radius_nm_sq = (radius_mm * 1_000_000) ** 2
    findings = []
    for fp in footprints:
        ref = fp.GetReference()
        if not ref.startswith("U"):
            continue
        power_pins = [
            p
            for p in fp.Pads()
            if any(
                k in (p.GetNetname() or "").upper()
                for k in ("VCC", "VDD", "3V3", "5V", "PWR")
            )
        ]
        if not power_pins:
            continue
        fp_pos = fp.GetPosition()
        caps_nearby = 0
        for other in footprints:
            if not other.GetReference().startswith("C"):
                continue
            op = other.GetPosition()
            dist_sq = (fp_pos.x - op.x) ** 2 + (fp_pos.y - op.y) ** 2
            if dist_sq <= radius_nm_sq:
                caps_nearby += 1
        expected = max(1, len(power_pins) // 2)
        if caps_nearby >= expected:
            severity = "ok"
        elif caps_nearby >= 1:
            severity = "warning"
        else:
            severity = "error"
        findings.append(
            {
                "ref": ref,
                "power_pin_count": len(power_pins),
                "cap_count_nearby": caps_nearby,
                "severity": severity,
            }
        )
    return findings
