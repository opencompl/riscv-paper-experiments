import json
import os
from pathlib import Path
import struct
import subprocess
import sys

import numpy as np
import pytest

from kernels.gendatautils import write_reference


@pytest.mark.parametrize("dtype,format", [(">f2", "e"), (">f4", "f"), (">f8", "d")])
def test_reference_is_row_major_little_endian(tmp_path, dtype, format):
    path = tmp_path / "reference.hex"
    # A transposed, big-endian array catches both layout and byte-order mistakes.
    data = np.array([[1, -2, 0.5], [4, -8, 16]], dtype=dtype).T
    write_reference(data, path)
    assert path.read_text().splitlines() == [
        struct.pack("<" + format, value).hex() for value in (1, 4, -2, -8, 0.5, 16)
    ]


def test_generator_separates_reference_from_c_inputs(tmp_path):
    root = Path(__file__).resolve().parents[1]
    params = tmp_path / "params.json"
    params.write_text(json.dumps({"M": 2, "N": 3, "precision": 32, "rmin": 1, "rmax": 1}))
    reference = tmp_path / "reference.hex"
    result = subprocess.run(
        [sys.executable, "-m", "kernels.sum.gendata", "-p", str(params),
         "--reference", str(reference)],
        cwd=root,
        env={**os.environ, "PYTHONPATH": str(root / "kernels")},
        text=True, capture_output=True, check=True,
    )
    assert "const float X[M * N]" in result.stdout
    assert "const float Y[M * N]" in result.stdout
    assert " G[" not in result.stdout
    assert bytes.fromhex(reference.read_text()) == struct.pack("<6f", 2, 2, 2, 2, 2, 2)


def test_fill_generator_separates_reference_from_c_inputs(tmp_path):
    root = Path(__file__).resolve().parents[1]
    params = tmp_path / "params.json"
    params.write_text(json.dumps({"M": 2, "N": 3, "precision": 32, "rmin": -1, "rmax": 1}))
    reference = tmp_path / "reference.hex"
    result = subprocess.run(
        [sys.executable, "-m", "kernels.fill.gendata", "-p", str(params),
         "--reference", str(reference)],
        cwd=tmp_path,
        env={**os.environ, "PYTHONPATH": os.pathsep.join([str(root), str(root / "kernels")])},
        text=True, capture_output=True, check=True,
    )
    assert "const float X = 4.0;" in result.stdout
    assert " Y[" not in result.stdout
    assert bytes.fromhex(reference.read_text()) == struct.pack("<6f", 4, 4, 4, 4, 4, 4)
