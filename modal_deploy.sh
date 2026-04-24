#!/usr/bin/env bash
# Deploy OrthoRoute function to Modal.
# Prereq: modal setup, and `modal secret create kicad-mcp` with NEXAR_* + JLCPCB_API_KEY.
set -euo pipefail
cd "$(dirname "$0")"
modal deploy src/modal_app/ortho_route.py
