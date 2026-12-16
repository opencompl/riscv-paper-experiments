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
    assert bytes.fromhex(reference.read_text()) == struct.pack("<6f", 4, 4, 4, 4, 4, 4)


@pytest.mark.parametrize("kernel,shape,format,failure", [
    ("sum", "1x2xf32", "f", "[1]"),
    ("ddot", "128xf64", "d", "[0]"),
    ("exp_micro", "16xf32", "f", None),
    ("exp_macro", "64xf64", "d", None),
])
def test_workflow_tolerance_defaults_and_overrides(tmp_path, kernel, shape, format, failure):
    root = Path(__file__).resolve().parents[1]
    (tmp_path / "default.yaml").write_text((root / "default.yaml").read_text())
    (tmp_path / "scripts").symlink_to(root / "scripts", target_is_directory=True)
    directory = tmp_path / "kernels" / kernel / shape
    logs = directory / "baseline.logs"
    logs.mkdir(parents=True)
    (directory / "reference.hex").write_text(struct.pack("<2" + format, 0, 100).hex())
    (logs / "results.hex").write_text(struct.pack("<2" + format, 0.005, 100.5).hex())
    snakefile = tmp_path / "Snakefile"
    target = f"kernels/{kernel}/{shape}/baseline.logs/verified.txt"

    # Exercise the configured defaults, partial overrides, and invalidating a pass.
    for overrides, expected_failure in [
        (None, failure),
        ({"rtol": 0.01}, None),
        ({"atol": 0.001, "rtol": 0.01}, "[0]"),
        ({"atol": 0.01, "rtol": 0.01}, None),
        ({}, "[1]"),
    ]:
        source = f'include: "{root / "Snakefile"}"\n'
        if overrides is not None:
            source += f'TOLERANCES["{kernel}"] = {overrides!r}\n'
        snakefile.write_text(source)
        result = subprocess.run(
            ["snakemake", "--snakefile", str(snakefile), "--cores", "1",
             "--allowed-rules", "check_results", "--", target],
            cwd=tmp_path, text=True, capture_output=True,
        )
        output = result.stdout + result.stderr
        if expected_failure is None:
            assert result.returncode == 0, output
            assert "All 2 results passed" in (tmp_path / target).read_text()
        else:
            assert result.returncode != 0, output
            assert "1/2 results failed comparison" in output
            assert expected_failure in output
            assert not (tmp_path / target).exists()
