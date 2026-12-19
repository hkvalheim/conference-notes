"""Level 2: parse_vtt.py output on realistic caption files, compared with a
stored expected output. See tests/fixtures/golden/README.md.

Regenerate after an intended change: UPDATE_GOLDEN=1 python3 -m pytest tests/test_golden.py
"""
import importlib.util
import os
import pathlib

import pytest

ROOT = pathlib.Path(__file__).resolve().parent.parent
GOLDEN = pathlib.Path(__file__).resolve().parent / "fixtures" / "golden"
spec = importlib.util.spec_from_file_location(
    "parse_vtt", ROOT / "skills/conference-notes/scripts/parse_vtt.py")
parse_vtt = importlib.util.module_from_spec(spec)
spec.loader.exec_module(parse_vtt)

# fixture -> extra command-line arguments
CASES = {
    "youtube-rolling.en-orig.vtt": [],
    "mlx-whisper.no.vtt": ["--all-lines"],
    "manual-two-line.en-US.vtt": ["--all-lines"],
}


def test_every_fixture_has_a_case():
    assert sorted(p.name for p in GOLDEN.glob("*.vtt")) == sorted(CASES)


@pytest.mark.parametrize("name", sorted(CASES))
def test_output_matches_expected(name, tmp_path, capsys):
    out = tmp_path / "out.txt"
    # Through main(), so file writing and the trailing newline are covered too.
    assert parse_vtt.main([str(GOLDEN / name), "--out", str(out), *CASES[name]]) == 0
    capsys.readouterr()
    expected = GOLDEN / name.replace(".vtt", ".expected.txt")
    if os.environ.get("UPDATE_GOLDEN"):
        expected.write_text(out.read_text(encoding="utf-8"), encoding="utf-8")
    assert out.read_text(encoding="utf-8") == expected.read_text(encoding="utf-8")
