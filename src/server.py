from importlib.metadata import PackageNotFoundError, version

from mcp.server.fastmcp import FastMCP
from starlette.applications import Starlette
from starlette.routing import Mount, Route
from starlette.responses import JSONResponse

try:
    VERSION = version("kicad-mcp")
except PackageNotFoundError:
    VERSION = "0.1.0-dev"

mcp = FastMCP("kicad-mcp")


async def health(_request):
    return JSONResponse({"status": "ok", "version": VERSION})


# Tool modules register via @mcp.tool() decorators at import time.
from src.tools import (  # noqa: E402,F401
    checks,
    helpers,
    kicad_ops,
    kikit_ops,
    orders,
    parts,
    routing,
)

app = Starlette(
    routes=[
        Route("/health", health),
        Mount("/", app=mcp.sse_app()),
    ]
)
