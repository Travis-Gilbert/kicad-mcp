"""Verification tools: DRC, ERC, impedance."""

from __future__ import annotations

from pydantic import BaseModel

from src.server import mcp
from src.lib import kicad_client


class DrcViolation(BaseModel):
    severity: str
    description: str
    location_mm: tuple[float, float] | None = None


class DrcResult(BaseModel):
    board_path: str
    violation_count: int
    violations: list[DrcViolation]


@mcp.tool()
def check_drc(board_path: str, rules_file: str | None = None) -> DrcResult:
    """Run DRC and return structured violations."""
    return DrcResult(**kicad_client.run_drc(board_path, rules_file))


class ErcResult(BaseModel):
    schematic_path: str
    violation_count: int
    violations: list[dict]


@mcp.tool()
def check_erc(schematic_path: str) -> ErcResult:
    """Run ERC on a schematic and return violations."""
    return ErcResult(**kicad_client.run_erc(schematic_path))


class ImpedanceResult(BaseModel):
    net: str
    width_mm: float
    zo_ohms: float
    assumed_dielectric_h_mm: float
    assumed_er: float


@mcp.tool()
def check_impedance(board_path: str, net_name: str) -> ImpedanceResult:
    """Stackup-aware characteristic impedance estimate (microstrip)."""
    return ImpedanceResult(**kicad_client.compute_impedance(board_path, net_name))
