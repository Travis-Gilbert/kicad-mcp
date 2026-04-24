"""Parts sourcing tools via Nexar GraphQL."""
from __future__ import annotations

from pydantic import BaseModel

from src.server import mcp
from src.lib.octopart import NexarClient

PARTS_QUERY = """
query Search($q: String!, $limit: Int!) {
  supSearch(q: $q, limit: $limit) {
    results { part { mpn manufacturer { name } shortDescription bestDatasheet { url } } }
  }
}
"""

STOCK_QUERY = """
query Stock($mpn: String!) {
  supSearchMpn(q: $mpn, limit: 1) {
    results { part { sellers { company { name } offers { inventoryLevel moq } } } }
  }
}
"""

COST_QUERY = """
query Cost($mpn: String!, $qty: Int!) {
  supSearchMpn(q: $mpn, limit: 1) {
    results { part { sellers { offers { prices(quantity: $qty) { price currency quantity } } } } }
  }
}
"""

JLC_BASIC_MFGS = {
    "YAGEO",
    "UNI-ROYAL",
    "HONGFA",
    "TDK",
    "MURATA",
    "SAMSUNG",
    "FH (GUANGDONG) ELECTRONICS",
}


class PartHit(BaseModel):
    mpn: str
    manufacturer: str
    description: str
    datasheet_url: str | None = None


class PartsSearchResult(BaseModel):
    query: str
    hits: list[PartHit]


@mcp.tool()
def parts_search(query: str, limit: int = 10) -> PartsSearchResult:
    """Search parts by description or MPN via Nexar."""
    client = NexarClient()
    data = client.query(PARTS_QUERY, {"q": query, "limit": limit})
    hits = []
    for r in data["supSearch"]["results"] or []:
        p = r["part"]
        hits.append(
            PartHit(
                mpn=p["mpn"],
                manufacturer=p["manufacturer"]["name"],
                description=p.get("shortDescription", ""),
                datasheet_url=(p.get("bestDatasheet") or {}).get("url"),
            )
        )
    return PartsSearchResult(query=query, hits=hits)


class StockLevel(BaseModel):
    distributor: str
    quantity: int
    moq: int | None = None


class StockResult(BaseModel):
    mpn: str
    stock: list[StockLevel]


@mcp.tool()
def parts_check_stock(
    mpn: str, distributors: list[str] | None = None
) -> StockResult:
    """Check stock across distributors (optionally filtered)."""
    client = NexarClient()
    data = client.query(STOCK_QUERY, {"mpn": mpn})
    results = data["supSearchMpn"]["results"] or []
    stock = []
    if results:
        for seller in results[0]["part"].get("sellers", []):
            name = seller["company"]["name"]
            if distributors and name.lower() not in {d.lower() for d in distributors}:
                continue
            for offer in seller.get("offers", []):
                stock.append(
                    StockLevel(
                        distributor=name,
                        quantity=offer.get("inventoryLevel", 0),
                        moq=offer.get("moq"),
                    )
                )
    return StockResult(mpn=mpn, stock=stock)


class BomLine(BaseModel):
    mpn: str
    quantity: int
    unit_price_usd: float | None = None
    line_total_usd: float | None = None


class BomCostResult(BaseModel):
    lines: list[BomLine]
    total_usd: float


@mcp.tool()
def parts_bom_cost(bom: list[dict], quantities: int = 1) -> BomCostResult:
    """bom: list of {mpn, qty_per_board}. Returns cost at `quantities` boards."""
    client = NexarClient()
    lines = []
    total = 0.0
    for item in bom:
        mpn = item["mpn"]
        per_board = int(item.get("qty_per_board", 1))
        total_qty = per_board * quantities
        data = client.query(COST_QUERY, {"mpn": mpn, "qty": total_qty})
        results = data["supSearchMpn"]["results"] or []
        best_price = None
        if results:
            for seller in results[0]["part"].get("sellers", []):
                for offer in seller.get("offers", []):
                    for price in offer.get("prices", []):
                        p = price.get("price")
                        if p and (best_price is None or p < best_price):
                            best_price = p
        line_total = (best_price or 0.0) * total_qty
        lines.append(
            BomLine(
                mpn=mpn,
                quantity=total_qty,
                unit_price_usd=best_price,
                line_total_usd=line_total,
            )
        )
        total += line_total
    return BomCostResult(lines=lines, total_usd=round(total, 2))


class JlcFilterResult(BaseModel):
    input_count: int
    basic_count: int
    basic_lines: list[dict]
    extended_lines: list[dict]


@mcp.tool()
def parts_jlc_basic_filter(bom: list[dict]) -> JlcFilterResult:
    """Split BOM into JLC Basic vs Extended by manufacturer heuristic."""
    basic, extended = [], []
    for item in bom:
        mfg = (item.get("manufacturer") or "").upper()
        if any(m in mfg for m in JLC_BASIC_MFGS):
            basic.append(item)
        else:
            extended.append(item)
    return JlcFilterResult(
        input_count=len(bom),
        basic_count=len(basic),
        basic_lines=basic,
        extended_lines=extended,
    )
