# kicad-mcp v0.1

FastMCP server exposing KiCad + routing + parts + panelization tools for Claude clients.

Full README with usage examples lands in Task 35. Local dev:

```bash
docker build -t kicad-mcp:dev .
docker run --rm kicad-mcp:dev pytest -v
```
