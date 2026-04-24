"""KiCad file ops. Every tool routes through `src.lib.kicad_client`."""

from __future__ import annotations

import base64
from typing import Literal

from pydantic import BaseModel

from src.server import mcp
from src.lib import kicad_client, storage


class BoardSummary(BaseModel):
    path: str
    component_count: int
    net_count: int
    layer_count: int
    stackup: list[dict]


@mcp.tool()
def kicad_read_board(path: str) -> BoardSummary:
    """Read a .kicad_pcb and return parts, nets, layers, stackup."""
    return BoardSummary(**kicad_client.read_board(path))


class SchematicSummary(BaseModel):
    path: str
    component_count: int
    sheet_count: int
    netlist_preview: str


@mcp.tool()
def kicad_read_schematic(path: str) -> SchematicSummary:
    """Read a .kicad_sch and return components, sheets, netlist preview."""
    return SchematicSummary(**kicad_client.read_schematic(path))


class PlaceResult(BaseModel):
    ref: str
    x_mm: float
    y_mm: float
    rotation_deg: float
    layer: str


@mcp.tool()
def kicad_place_component(
    board_path: str,
    ref: str,
    x_mm: float,
    y_mm: float,
    rotation_deg: float = 0.0,
    layer: str = "F.Cu",
) -> PlaceResult:
    """Move a footprint to (x_mm, y_mm) on `layer`."""
    return PlaceResult(
        **kicad_client.place_component(board_path, ref, x_mm, y_mm, rotation_deg, layer)
    )


class GerberResult(BaseModel):
    output_dir: str
    files: list[str]


@mcp.tool()
def kicad_export_gerbers(board_path: str, output_dir: str) -> GerberResult:
    """Export gerbers + drill files to output_dir."""
    return GerberResult(**kicad_client.export_gerbers(board_path, output_dir))


class BomResult(BaseModel):
    format: str
    lines: list[str]


@mcp.tool()
def kicad_export_bom(
    schematic_path: str, format: Literal["csv", "jlc"] = "csv"
) -> BomResult:
    """Export BOM from schematic. format=csv or jlc."""
    data = kicad_client.export_bom(schematic_path, format)
    return BomResult(format=data["format"], lines=data["lines"])


class PnpResult(BaseModel):
    output_path: str
    rows: int


@mcp.tool()
def kicad_export_pick_and_place(board_path: str, output_dir: str) -> PnpResult:
    """Export pick-and-place CSV for assembly."""
    return PnpResult(**kicad_client.export_pick_and_place(board_path, output_dir))


class UploadResult(BaseModel):
    path: str
    size_bytes: int


@mcp.tool()
def upload_board(name: str, data_b64: str) -> UploadResult:
    """Upload a board via base64. Returns resolved path on volume."""
    data = base64.b64decode(data_b64)
    p = storage.write_bytes(f"boards/{name}", data)
    return UploadResult(path=str(p), size_bytes=len(data))


class DownloadResult(BaseModel):
    path: str
    data_b64: str


@mcp.tool()
def download_artifact(path: str) -> DownloadResult:
    """Download a file from the Railway volume as base64."""
    data = storage.read_bytes(path)
    return DownloadResult(path=path, data_b64=base64.b64encode(data).decode("ascii"))
