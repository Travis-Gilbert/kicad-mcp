# Deploy checklist

## Railway

1. `railway link`
2. `railway volume create --size 5` then mount at `/data`
3. Set envs: `NEXAR_CLIENT_ID`, `NEXAR_CLIENT_SECRET`, `MODAL_ORTHO_GPU=H100-80GB`
4. `railway up`

## Modal

1. `modal token set`
2. `modal secret create kicad-mcp NEXAR_CLIENT_ID=... NEXAR_CLIENT_SECRET=... JLCPCB_API_KEY=...`
3. `./modal_deploy.sh`

## Verify

1. `curl https://<railway-url>/health` returns `{"status":"ok","version":"0.1.0"}`
2. From Claude client: `kicad_read_board` on a sample board
3. `route_ortho` on a small board. Verify Modal invocation in logs.
