from pathlib import Path

from coa.__main__ import main

EXAMPLE = Path(__file__).resolve().parent.parent / "scenarios" / "example_convoy.yaml"


def test_cli_prints_table_and_explanation(capsys):
    assert main([str(EXAMPLE)]) == 0
    out = capsys.readouterr().out
    assert "Success" in out
    assert "Hazard-avoiding shortest path" in out
    assert "Recommended:" in out


def test_cli_seed_override(capsys):
    assert main([str(EXAMPLE), "--seed", "7"]) == 0
    assert "seed 7" in capsys.readouterr().out


def test_cli_reports_bad_file(tmp_path, capsys):
    bad = tmp_path / "bad.yaml"
    bad.write_text("name: x\n")
    assert main([str(bad)]) == 1
    assert "invalid scenario" in capsys.readouterr().err


def test_cli_reports_missing_file(capsys):
    assert main(["does-not-exist.yaml"]) == 1
    assert "error" in capsys.readouterr().err


def test_cli_sensitivity(capsys):
    assert main([str(EXAMPLE), "--sensitivity"]) == 0
    out = capsys.readouterr().out
    assert "Sensitivity" in out
    assert "time limit, 20% lower: 26 -> 21" in out
