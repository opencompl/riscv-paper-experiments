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
    params.write_text(json.dumps({
        "M": 2, "N": 3, "precision": 32, "rmin": 1, "rmax": 1,
    }))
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


def test_unmigrated_generator_keeps_embedded_reference(tmp_path):
    root = Path(__file__).resolve().parents[1]
    params = tmp_path / "params.json"
    params.write_text(json.dumps({
        "M": 2, "N": 3, "precision": 32, "rmin": -1, "rmax": 1,
    }))
    result = subprocess.run(
        [sys.executable, "-m", "kernels.fill.gendata", "-p", str(params)],
        cwd=tmp_path,
        env={**os.environ, "PYTHONPATH": os.pathsep.join([str(root), str(root / "kernels")])},
        text=True, capture_output=True, check=True,
    )
    assert "const float X = 4.0;" in result.stdout
    assert "const float Y[M * N]" in result.stdout
    assert not list(tmp_path.glob("*.hex"))


def test_workflow_reads_tolerances_without_changing_data_params(tmp_path):
    root = Path(__file__).resolve().parents[1]
    (tmp_path / "default.yaml").write_text((root / "default.yaml").read_text())
    (tmp_path / "scripts").symlink_to(root / "scripts", target_is_directory=True)
    snakefile = tmp_path / "Snakefile"
    include = f'include: "{root / "Snakefile"}"\n'
    snakefile.write_text(include)
    shape = tmp_path / "kernels/sum/1x2xf32"
    logs = shape / "baseline.logs"
    logs.mkdir(parents=True)
    (shape / "reference.hex").write_text(struct.pack("<2f", 0, 100).hex())
    (logs / "results.hex").write_text(struct.pack("<2f", 0.005, 100.5).hex())
    target = "kernels/sum/1x2xf32/baseline.logs/verified.txt"
    command = ["snakemake", "--snakefile", str(snakefile),
               "--directory", str(tmp_path), "--cores", "1"]
    subprocess.run(
        [*command, "--allowed-rules", "kernel_generate_params",
         "--", "kernels/sum/1x2xf32/params.json"],
        cwd=tmp_path, check=True,
    )
    params_path = shape / "params.json"
    assert json.loads(params_path.read_text()) == {
        "M": 1, "N": 2, "precision": 32, "rmin": -1000.0, "rmax": 1000.0,
    }
    params_mtime = params_path.stat().st_mtime_ns

    # Each tolerance must act independently; tightening them invalidates a pass.
    for tolerances, failure in [
        ({"atol": 0.01, "rtol": 0}, "[1]"),
        ({"atol": 0.001, "rtol": 0.01}, "[0]"),
        ({"atol": 0.01, "rtol": 0.01}, None),
        ({"atol": 0.01, "rtol": 0}, "[1]"),
    ]:
        snakefile.write_text(include + f'TOLERANCES["sum"] = {tolerances!r}\n')
        result = subprocess.run(
            [*command, "--allowed-rules", "check_results", "--", target],
            cwd=tmp_path,
            text=True, capture_output=True,
        )
        output = result.stdout + result.stderr
        if failure is not None:
            assert result.returncode != 0, output
            assert "1/2 results failed comparison" in output
            assert failure in output
            assert not (tmp_path / target).exists()
        else:
            assert result.returncode == 0, output
            assert "All 2 results passed" in (tmp_path / target).read_text()
    assert params_path.stat().st_mtime_ns == params_mtime


@pytest.mark.parametrize("kernel,shape,expected", [
    ("fill", "4x8xf32", (0.01, 0)),
    ("ddot", "128xf64", (0, 0.01)),
    ("exp_micro", "16xf16", (0.01, 0.01)),
])
def test_workflow_passes_tolerances_to_compiled_main(tmp_path, kernel, shape, expected):
    root = Path(__file__).resolve().parents[1]
    (tmp_path / "default.yaml").write_text((root / "default.yaml").read_text())
    snakefile = tmp_path / "Snakefile"
    include = f'include: "{root / "Snakefile"}"\n'
    snakefile.write_text(include)
    directory = tmp_path / "kernels" / kernel / shape
    directory.mkdir(parents=True)
    (directory / "data.h").touch()
    # Execute a native harness to observe the values delivered by the build rule.
    (directory.parent / "main.c").write_text(
        '#include <stdio.h>\n'
        'int main() { printf("%.6g %.6g\\n", (double)ATOL, (double)RTOL); }\n'
    )
    assembly = directory / "main.S"
    executable = directory / "main"
    for atol, rtol in (expected, (0.125, 0.25)):
        subprocess.run(
            ["snakemake", "--snakefile", str(snakefile), "--cores", "1",
             "--allowed-rules", "cc_compile_shared_main",
             "--config", "cc=cc", "cflags=[]", "--",
             f"kernels/{kernel}/{shape}/main.S"],
            cwd=tmp_path, check=True,
        )
        subprocess.run(["cc", str(assembly), "-o", str(executable)], check=True)
        result = subprocess.run([str(executable)], text=True, capture_output=True, check=True)
        assert tuple(map(float, result.stdout.split())) == (atol, rtol)
        snakefile.write_text(
            include + f'TOLERANCES["{kernel}"] = {{"atol": 0.125, "rtol": 0.25}}\n'
        )
