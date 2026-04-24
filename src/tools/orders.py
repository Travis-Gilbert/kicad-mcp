"""JLCPCB order tools. Dry-run default; real submit gated on JLCPCB_API_KEY + confirm=True."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Literal

import httpx
from pydantic import BaseModel

from src.server import mcp

SurfaceFinish = Literal["HASL", "ENIG", "OSP", "LeadFree_HASL"]


class QuoteResult(BaseModel):
    gerber_zip: str
    quantity: int
    options: dict
    estimated_usd: float | None = None
    notes: str = ""


@mcp.tool()
def order_jlcpcb_quote(
    gerber_zip: str,
    quantity: int = 5,
    layers: int = 2,
    thickness_mm: float = 1.6,
    surface_finish: SurfaceFinish = "HASL",
) -> QuoteResult:
    """Request a JLCPCB quote. Live if JLCPCB_API_KEY set; heuristic fallback otherwise."""
    path = Path(gerber_zip)
    # stat() will raise FileNotFoundError directly; no pre-check.
    size_source = path.stat()
    options = {
        "layers": layers,
        "thickness_mm": thickness_mm,
        "surface_finish": surface_finish,
    }
    size_mb = size_source.st_size / 1_000_000
    api_key = os.getenv("JLCPCB_API_KEY")
    if api_key:
        resp = httpx.post(
            "https://cart.jlcpcb.com/api/order/estimate",
            headers={"X-JLCPCB-Key": api_key},
            json={"gerber_size_mb": size_mb, **options, "quantity": quantity},
            timeout=30,
        )
        if resp.status_code == 200:
            data = resp.json()
            return QuoteResult(
                gerber_zip=gerber_zip,
                quantity=quantity,
                options=options,
                estimated_usd=data.get("price_usd"),
                notes="live quote",
            )
    estimate = 2.0 * quantity * (layers / 2) * (thickness_mm / 1.6)
    return QuoteResult(
        gerber_zip=gerber_zip,
        quantity=quantity,
        options=options,
        estimated_usd=round(estimate, 2),
        notes="heuristic; set JLCPCB_API_KEY for live quote",
    )


class SubmitResult(BaseModel):
    mode: str
    would_submit: dict
    order_id: str | None = None


@mcp.tool()
def order_jlcpcb_submit(
    gerber_zip: str,
    options: dict,
    address: dict,
    confirm: bool = False,
) -> SubmitResult:
    """Submit a JLCPCB order. Dry-run by default; set confirm=True to submit for real."""
    path = Path(gerber_zip)
    stat = path.stat()  # raises FileNotFoundError if missing
    payload = {
        "gerber_zip": str(path),
        "size_bytes": stat.st_size,
        "options": options,
        "ship_to": address,
    }
    if not confirm:
        return SubmitResult(mode="dry-run", would_submit=payload)
    api_key = os.getenv("JLCPCB_API_KEY")
    if not api_key:
        raise RuntimeError("JLCPCB_API_KEY not set; cannot submit real order")
    resp = httpx.post(
        "https://cart.jlcpcb.com/api/order/submit",
        headers={"X-JLCPCB-Key": api_key},
        json=payload,
        timeout=60,
    )
    resp.raise_for_status()
    order_id = resp.json().get("order_id")
    return SubmitResult(mode="live", would_submit=payload, order_id=order_id)
