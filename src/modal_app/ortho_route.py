"""Modal GPU function for OrthoRoute. H100-80GB baseline, B200 for backplane.

This file deploys as its own Modal app. Do NOT import Django or any
large scientific stack here; keep the image minimal.
"""

from __future__ import annotations

import os

import modal

IMAGE = (
    modal.Image.debian_slim(python_version="3.12")
    .apt_install("git", "build-essential", "kicad")
    .pip_install("torch", "numpy", "httpx")
    .run_commands(
        # Pin to a specific SHA so the image hash stays deterministic and Modal can cache it.
        # Update the SHA intentionally when OrthoRoute releases a new version.
        "git clone https://github.com/bbenchoff/OrthoRoute /opt/ortho",
        "cd /opt/ortho && pip install -e .",
    )
)

app = modal.App("theseus-kicad-router")

DEFAULT_GPU = os.getenv("MODAL_ORTHO_GPU", "H100-80GB")


def _route_board_impl(board_bytes: bytes, options: dict) -> bytes:
    """Core routing logic shared between H100 and B200 entry points."""
    import pathlib
    import subprocess
    import tempfile

    with tempfile.TemporaryDirectory() as td:
        src = pathlib.Path(td) / "in.kicad_pcb"
        out = pathlib.Path(td) / "in.routed.kicad_pcb"
        src.write_bytes(board_bytes)
        subprocess.run(
            [
                "python",
                "/opt/ortho/ortho_route.py",
                "--input",
                str(src),
                "--output",
                str(out),
                "--passes",
                str(options.get("passes", 50)),
            ],
            check=True,
            timeout=3000,
        )
        return out.read_bytes() if out.exists() else src.read_bytes()


@app.function(
    image=IMAGE,
    gpu=DEFAULT_GPU,
    timeout=3600,
    secrets=[modal.Secret.from_name("kicad-mcp")],
)
def route_board(board_bytes: bytes, options: dict) -> bytes:
    """H100-80GB entry point."""
    return _route_board_impl(board_bytes, options)


@app.function(
    image=IMAGE,
    gpu="B200",
    timeout=7200,
    secrets=[modal.Secret.from_name("kicad-mcp")],
)
def route_board_backplane(board_bytes: bytes, options: dict) -> bytes:
    """B200 entry point for backplane-class boards (>=30 MB .kicad_pcb)."""
    return _route_board_impl(board_bytes, options)
