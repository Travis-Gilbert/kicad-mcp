# kicad-mcp v0.1

FastMCP server exposing KiCad + routing + parts + panelization tools
for Claude clients. Single service on Railway, Modal for GPU routing.

## v0.1 tool surface (24 tools)

- **kicad_*** — `kicad_read_board`, `kicad_read_schematic`, `kicad_place_component`, `kicad_export_gerbers`, `kicad_export_bom`, `kicad_export_pick_and_place`, `upload_board`, `download_artifact`
- **check_*** — `check_drc`, `check_erc`, `check_impedance`
- **route_*** — `route_ortho` (Modal GPU), `route_freerouting` (CPU fallback)
- **parts_*** — `parts_search`, `parts_check_stock`, `parts_bom_cost`, `parts_jlc_basic_filter`
- **kikit_*** — `kikit_panelize`, `kikit_present`, `kikit_jlc_export`
- **order_*** — `order_jlcpcb_quote`, `order_jlcpcb_submit` (dry-run default)
- **helpers** — `review_decoupling`, `suggest_pin_assignment`

The five `theseus_*` intelligence tools are deferred to v0.2 (depend on
sub-project 2: `theseus-board-compiler`). See ADR 0006.

## Example Claude session

> Read this board, run DRC, fix violations, route remaining nets on GPU,
> panelize 2x2, give me a JLC quote.

Maps to:

1. `kicad_read_board(path)`
2. `check_drc(path)`
3. `kicad_place_component(...)` for each fix
4. `route_ortho(path)` (H100 baseline, B200 for backplane)
5. `kikit_panelize(path, 2, 2, 3.0, panel_path)`
6. `kikit_jlc_export(panel_path, jlc_dir)` then `order_jlcpcb_quote(gerbers_zip)`

## Local dev

```bash
docker build -t kicad-mcp:dev .
docker run --rm -v $(pwd)/tests/fixtures:/data kicad-mcp:dev pytest -v
```

## Deploy

See `docs/deploy-checklist.md`.

## Architecture

See the planning directory in Index-API: `docs/plans/theseus-hardware/design-doc.md` and `decisions/`.

## Safety rails

- `order_jlcpcb_submit` is dry-run by default (`confirm=False`). Real submission requires both `confirm=True` AND `JLCPCB_API_KEY`.
- `route_ortho` writes `*.routed.kicad_pcb`; never overwrites input.
- Backplane-class boards (>=30 MB) require `confirm_large_job=True` to run on B200.
- `theseus_*` tools are not registered in v0.1.

## License

TBD (greenfield repo).
