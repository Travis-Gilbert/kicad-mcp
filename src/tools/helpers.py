"""Helpers that don't require Theseus intelligence: rule-based decoupling review
and constraint-solver pin assignment.
"""

from __future__ import annotations

from pydantic import BaseModel

from src.server import mcp
from src.lib import kicad_client


class DecouplingFinding(BaseModel):
    ref: str
    power_pin_count: int
    cap_count_nearby: int
    severity: str


class DecouplingReport(BaseModel):
    board_path: str
    findings: list[DecouplingFinding]


@mcp.tool()
def review_decoupling(board_path: str, radius_mm: float = 3.0) -> DecouplingReport:
    """For each IC, check decoupling cap count within `radius_mm` of power pins."""
    findings = [
        DecouplingFinding(**f)
        for f in kicad_client.find_decoupling_issues(board_path, radius_mm)
    ]
    return DecouplingReport(board_path=board_path, findings=findings)


class PinAssignment(BaseModel):
    function: str
    pin: str
    pin_number: int


class PinSuggestion(BaseModel):
    mcu_part: str
    assignments: list[PinAssignment]
    unassigned: list[str]


RP2040_PIN_MAP = {
    "uart_tx": ("GP0", 2),
    "uart_rx": ("GP1", 3),
    "i2c0_sda": ("GP4", 6),
    "i2c0_scl": ("GP5", 7),
    "spi0_sck": ("GP2", 4),
    "spi0_mosi": ("GP3", 5),
    "usb_dp": ("USB_DP", 47),
    "usb_dm": ("USB_DM", 46),
}


@mcp.tool()
def suggest_pin_assignment(mcu_part: str, requirements: list[str]) -> PinSuggestion:
    """Assign required peripherals to MCU pins.

    requirements: list of function names like 'uart_tx', 'i2c0_sda'.
    Returns a simple mapping for known MCUs; unknown MCUs return empty.
    """
    assignments: list[PinAssignment] = []
    unassigned: list[str] = []
    if "RP2040" not in mcu_part.upper():
        return PinSuggestion(
            mcu_part=mcu_part, assignments=[], unassigned=list(requirements)
        )
    for req in requirements:
        mapping = RP2040_PIN_MAP.get(req.lower())
        if mapping:
            assignments.append(
                PinAssignment(function=req, pin=mapping[0], pin_number=mapping[1])
            )
        else:
            unassigned.append(req)
    return PinSuggestion(
        mcu_part=mcu_part, assignments=assignments, unassigned=unassigned
    )
