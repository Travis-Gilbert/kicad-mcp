from mcp.server.fastmcp import FastMCP
from starlette.applications import Starlette
from starlette.routing import Route, Mount
from starlette.responses import JSONResponse

mcp = FastMCP("kicad-mcp", version="0.1.0")


async def health(_request):
    return JSONResponse({"status": "ok", "version": "0.1.0"})


# Tool imports register via decorators
from src.tools import kicad_ops  # noqa: E402,F401

app = Starlette(
    routes=[
        Route("/health", health),
        Mount("/", app=mcp.sse_app()),
    ]
)
