"""Autorouting tools: Freerouting CPU fallback + OrthoRoute GPU on Modal."""

from __future__ import annotations

import os
import subprocess
from pathlib import Path
from typing import Literal

from pydantic import BaseModel

from src.server import mcp

FREEROUTING_JAR = "/opt/freerouting/freerouting-executable.jar"
BACKPLANE_THRESHOLD_MB = 30

GpuClass = Literal["H100-80GB", "B200"]


class FreeroutingResult(BaseModel):
    output_path: str
    routed: bool


@mcp.tool()
def route_freerouting(board_path: str, passes: int = 20) -> FreeroutingResult:
    """CPU autoroute via Freerouting Java CLI. Writes *.routed.kicad_pcb."""
    src = Path(board_path)
    if not src.exists():
        raise FileNotFoundError(board_path)
    out = src.with_suffix("").with_suffix(".routed.kicad_pcb")
    with subprocess.Popen(
        [
            "java",
            "-jar",
            FREEROUTING_JAR,
            "-de",
            str(src),
            "-do",
            str(out),
            "-mp",
            str(passes),
        ],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    ) as p:
        try:
            p.wait(timeout=1800)
        except subprocess.TimeoutExpired:
            p.kill()
            raise
    return FreeroutingResult(output_path=str(out), routed=out.exists())


class OrthoRouteResult(BaseModel):
    output_path: str
    gpu_class: GpuClass
    duration_seconds: float | None = None


@mcp.tool()
def route_ortho(
    board_path: str, passes: int = 50, confirm_large_job: bool = False
) -> OrthoRouteResult:
    """GPU autoroute via OrthoRoute on Modal. Writes *.routed.kicad_pcb.

    Small boards (<30 MB) run on H100. Backplane-class (>=30 MB) require
    confirm_large_job=True and escalate to B200.
    """
    src = Path(board_path)
    try:
        size_mb = src.stat().st_size / 1_000_000
    except FileNotFoundError:
        raise
    is_backplane = size_mb >= BACKPLANE_THRESHOLD_MB
    if is_backplane and not confirm_large_job:
        raise RuntimeError(
            f"Board is {size_mb:.1f} MB (backplane-class, threshold={BACKPLANE_THRESHOLD_MB} MB). "
            f"Pass confirm_large_job=True to run on B200."
        )
    gpu_class: GpuClass = (
        "B200" if is_backplane else os.getenv("MODAL_ORTHO_GPU", "H100-80GB")  # type: ignore[assignment]
    )
    try:
        import modal  # noqa: F401
    except ImportError:
        raise RuntimeError("modal package not installed; cannot route_ortho.")
    from src.modal_app.ortho_route import app, route_board, route_board_backplane

    fn = route_board_backplane if is_backplane else route_board
    with app.run():
        routed_bytes = fn.remote(src.read_bytes(), {"passes": passes})
    out = src.with_suffix("").with_suffix(".routed.kicad_pcb")
    out.write_bytes(routed_bytes)
    return OrthoRouteResult(output_path=str(out), gpu_class=gpu_class)
