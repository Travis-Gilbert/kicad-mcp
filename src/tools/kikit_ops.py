"""KiKit panel + fab prep wrappers."""

from __future__ import annotations

import subprocess
from pathlib import Path

from pydantic import BaseModel

from src.server import mcp


class PanelizeResult(BaseModel):
    output_path: str
    rows: int
    cols: int


@mcp.tool()
def kikit_panelize(
    board_path: str,
    rows: int,
    cols: int,
    spacing_mm: float,
    output_path: str,
) -> PanelizeResult:
    """Panelize a board into rows x cols grid with mousebites + tabs."""
    cmd = [
        "kikit",
        "panelize",
        "--layout",
        f"grid; rows: {rows}; cols: {cols}; space: {spacing_mm}mm",
        "--tabs",
        "fixed; width: 3mm; vcount: 2",
        "--cuts",
        "mousebites; drill: 0.5mm; spacing: 0.8mm; offset: -0.25mm",
        "--framing",
        "frame; width: 5mm; space: 2mm",
        board_path,
        output_path,
    ]
    subprocess.run(cmd, check=True, capture_output=True, timeout=180)
    return PanelizeResult(output_path=output_path, rows=rows, cols=cols)


class PresentResult(BaseModel):
    output_dir: str
    files: list[str]


@mcp.tool()
def kikit_present(board_path: str, output_dir: str) -> PresentResult:
    """Produce 3D renders (front/back) using kikit present."""
    Path(output_dir).mkdir(parents=True, exist_ok=True)
    subprocess.run(
        [
            "kikit",
            "present",
            "boardpage",
            "--name",
            "board",
            "--description",
            "auto",
            "--boards",
            board_path,
            output_dir,
        ],
        check=True,
        capture_output=True,
        timeout=240,
    )
    files = sorted(str(p) for p in Path(output_dir).iterdir())
    return PresentResult(output_dir=output_dir, files=files)


class JlcExportResult(BaseModel):
    output_dir: str
    gerbers_path: str
    bom_path: str
    cpl_path: str


@mcp.tool()
def kikit_jlc_export(board_path: str, output_dir: str) -> JlcExportResult:
    """Export JLC-format gerbers + BOM + CPL using kikit fab jlcpcb."""
    Path(output_dir).mkdir(parents=True, exist_ok=True)
    subprocess.run(
        ["kikit", "fab", "jlcpcb", "--assembly", board_path, output_dir],
        check=True,
        capture_output=True,
        timeout=240,
    )
    gerbers = str(Path(output_dir) / "gerbers.zip")
    bom = str(Path(output_dir) / "bom.csv")
    cpl = str(Path(output_dir) / "pos.csv")
    return JlcExportResult(
        output_dir=output_dir,
        gerbers_path=gerbers,
        bom_path=bom,
        cpl_path=cpl,
    )
