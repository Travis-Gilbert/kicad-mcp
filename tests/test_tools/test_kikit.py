import shutil
from pathlib import Path

import pytest


def test_panelize_produces_output(sample_board_path, tmp_path):
    pytest.importorskip("pcbnew")
    if shutil.which("kikit") is None:
        pytest.skip("kikit not installed")
    from src.tools.kikit_ops import kikit_panelize

    out = tmp_path / "panel.kicad_pcb"
    res = kikit_panelize(sample_board_path, 2, 2, 3.0, str(out))
    assert out.exists()
    assert res.rows == 2


def test_present_smoke(sample_board_path, tmp_path):
    if shutil.which("kikit") is None:
        pytest.skip("kikit not installed")
    from src.tools.kikit_ops import kikit_present

    res = kikit_present(sample_board_path, str(tmp_path))
    assert len(res.files) > 0


def test_jlc_export(sample_board_path, tmp_path):
    if shutil.which("kikit") is None:
        pytest.skip("kikit not installed")
    from src.tools.kikit_ops import kikit_jlc_export

    res = kikit_jlc_export(sample_board_path, str(tmp_path))
    assert Path(res.output_dir).exists()
