from mcp.server.fastmcp import FastMCP
from starlette.applications import Starlette
from starlette.routing import Route, Mount
from starlette.responses import JSONResponse

mcp = FastMCP("kicad-mcp")
VERSION = "0.1.0"


async def health(_request):
    return JSONResponse({"status": "ok", "version": VERSION})


# Tool imports register via decorators
from src.tools import (  # noqa: E402,F401
    kicad_ops,
    checks,
    parts,
    kikit_ops,
    routing,
    orders,
    helpers,
)

app = Starlette(
    routes=[
        Route("/health", health),
        Mount("/", app=mcp.sse_app()),
    ]
)
