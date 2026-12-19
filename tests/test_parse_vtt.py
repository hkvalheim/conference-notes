"""Tests for skills/conference-notes/scripts/parse_vtt.py. Run: python3 -m pytest tests/"""
import importlib.util
import json
import pathlib
import shutil

import pytest

ROOT = pathlib.Path(__file__).resolve().parent.parent
FIXTURES = pathlib.Path(__file__).resolve().parent / "fixtures"
spec = importlib.util.spec_from_file_location(
    "parse_vtt", ROOT / "skills/conference-notes/scripts/parse_vtt.py")
parse_vtt = importlib.util.module_from_spec(spec)
spec.loader.exec_module(parse_vtt)


def test_rolling_captions_give_each_line_once_without_gaps():
    lines = parse_vtt.parse_vtt(str(FIXTURES / "rolling.en-orig.vtt"))
    assert lines == [
        "[00:00:00] welcome to the talk",
        "[00:00:02] today we cover agents",
        "[01:02:03] and that's it",
    ]


def test_manual_captions_keep_both_lines_with_all_lines():
    lines = parse_vtt.parse_vtt(str(FIXTURES / "manual.en-US.vtt"), all_lines=True)
    assert lines == [
        "[00:00:01] So the first thing I want to say is that agents need context.",
        "[00:00:04] Thank you.",
    ]


def test_default_mode_drops_first_line_of_two_line_manual_cue():
    # Documents why --all-lines exists.
    lines = parse_vtt.parse_vtt(str(FIXTURES / "manual.en-US.vtt"))
    assert lines[0] == "[00:00:01] is that agents need context."


def test_start_and_end_limit_the_range():
    lines = parse_vtt.parse_vtt(str(FIXTURES / "rolling.en-orig.vtt"),
                                start_ts="00:00:05", end_ts="00:10:00")
    assert lines == ["[00:00:05] today we cover agents"]


@pytest.mark.parametrize("name, expected", [
    ("Talk.en.vtt", "Talk.txt"),
    ("Talk.en-orig.vtt", "Talk.en-orig.txt"),
    ("Talk.no.vtt", "Talk.no.txt"),
    ("source.vtt", "source.txt"),
])
def test_output_names_keep_tracks_apart(name, expected):
    assert parse_vtt.default_out_path(name) == expected


def test_directory_mode_converts_every_track(tmp_path, capsys):
    for f in FIXTURES.glob("*.vtt"):
        shutil.copy(f, tmp_path)
    assert parse_vtt.main([str(tmp_path), "--duration", "6"]) == 0
    summary = json.loads(capsys.readouterr().out)
    outputs = sorted(pathlib.Path(s["output"]).name for s in summary)
    assert outputs == ["manual.en-US.txt", "rolling.en-orig.txt"]
    rolling = next(s for s in summary if s["output"].endswith("rolling.en-orig.txt"))
    assert rolling["words"] == 11
    assert rolling["words_per_minute"] == 110


def test_directory_mode_rejects_single_file_options(tmp_path):
    shutil.copy(FIXTURES / "manual.en-US.vtt", tmp_path)
    assert parse_vtt.main([str(tmp_path), "--start", "00:00:01"]) == 1
