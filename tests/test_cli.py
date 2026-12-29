import os
import subprocess
import sys
from pathlib import Path

import pandas as pd
import pytest

from main import save_file


MAIN = Path(__file__).resolve().parents[1] / "main.py"


def run_cli(*args):
    return subprocess.run(
        [sys.executable, "-B", str(MAIN), *map(str, args)],
        capture_output=True,
        text=True,
        encoding="utf-8",
        env=dict(os.environ, PYTHONUTF8="1"),
    )


@pytest.mark.parametrize("threshold, expected", [(None, 2), ("3000", 1)])
def test_cli_processing(tmp_path, threshold, expected):
    source = tmp_path / "input.csv"
    output = tmp_path / "out.xlsx"
    save_file(pd.DataFrame({"Цена": [1500, 5000]}), source)
    args = ["--input", source, "--output", output]
    if threshold is not None:
        args += ["--min-price", threshold]
    run = run_cli(*args)
    assert run.returncode == 0, run.stderr
    assert len(pd.read_excel(output)) == expected


def test_cli_errors_and_help(tmp_path):
    assert run_cli("--help").returncode == 0
    assert run_cli().returncode == 2
    assert run_cli("--input", "a.csv", "--output", "b.csv", "--min-price", "-1").returncode == 2
    assert run_cli("--input", "a.csv", "--output", "b.csv", "--min-price", "abc").returncode == 2
    run = run_cli("--input", tmp_path / "missing.csv", "--output", tmp_path / "out.csv")
    assert run.returncode == 1
    assert "Ошибка" in run.stderr
