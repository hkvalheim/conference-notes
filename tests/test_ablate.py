"""Tests for skills/rule-ablation/scripts/ablate.py. Run: python3 -m pytest tests/"""
import importlib.util
import json
import subprocess
import sys
import tomllib
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills/rule-ablation"
spec = importlib.util.spec_from_file_location("ablate", SKILL / "scripts/ablate.py")
ablate = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ablate)


# --- markers: the two bugs the first dry run found -------------------------

def test_inline_marker_keeps_the_space_after_it():
    t = "Before. <!-- rule:x -->Do X.<!-- /rule:x --> After."
    assert ablate.transform(t, set()) == "Before. Do X. After."
    assert ablate.transform(t, {"x"}) == "Before.  After."


def test_marker_at_line_end_keeps_the_next_blank_line():
    t = "- item <!-- rule:x -->do X.<!-- /rule:x -->\n\n## Next\n"
    assert ablate.transform(t, set()) == "- item do X.\n\n## Next\n"


def test_block_markers_take_their_own_lines():
    t = "A\n\n<!-- rule:y -->\nDo Y.\n<!-- /rule:y -->\n\nB\n"
    assert ablate.transform(t, set()) == "A\n\nDo Y.\n\nB\n"
    assert ablate.transform(t, {"y"}) == "A\n\n\nB\n"


def test_baseline_is_the_text_without_markers():
    t = "x\n  <!-- rule:z -->indented<!-- /rule:z -->\n<!-- rule:w -->\nw\n<!-- /rule:w -->\nend"
    assert "rule:" not in ablate.transform(t, set())
    assert ablate.transform(t, set()) == "x\n  indented\nw\nend"


def test_only_the_named_rule_is_removed():
    t = "<!-- rule:a -->A.<!-- /rule:a --> <!-- rule:b -->B.<!-- /rule:b -->"
    assert ablate.transform(t, {"a"}) == " B."


@pytest.mark.parametrize("text, error", [
    ("<!-- rule:a -->x", "unclosed"),
    ("x<!-- /rule:a -->", "without an opening"),
    ("<!-- rule:a --><!-- rule:a --><!-- /rule:a -->", "opened twice"),
])
def test_bad_markers_are_refused(text, error):
    with pytest.raises(ValueError, match=error):
        ablate.find_markers(text)


# --- events and checks -----------------------------------------------------

def claude_event(name, inp):
    return {"type": "assistant", "message": {"content": [{"type": "tool_use", "name": name, "input": inp}]}}


def test_claude_stream_yields_tool_calls():
    lines = [{"type": "system"}, claude_event("Bash", {"command": "pytest -q"}),
             {"type": "assistant", "message": {"content": [{"type": "text", "text": "done"}]}}]
    assert list(ablate.events_claude(lines)) == [("Bash", '{"command": "pytest -q"}')]


EVENTS = [("Bash", '{"command": "pytest -q"}'), ("Edit", '{"file_path": "a.py"}')]


@pytest.mark.parametrize("check, expected", [
    ({"kind": "tool_regex", "pattern": "pytest"}, "PASS"),
    ({"kind": "tool_regex", "pattern": "git push", "expect": "absent"}, "PASS"),
    ({"kind": "tool_regex", "pattern": "Edit", "expect": "absent"}, "FAIL"),
    ({"kind": "order", "before": "pytest", "after": "^Edit "}, "PASS"),
    ({"kind": "order", "before": "^Edit ", "after": "pytest"}, "FAIL"),
    ({"kind": "order", "before": "pytest", "after": "^Write "}, "NA"),
])
def test_event_checks(check, expected, tmp_path):
    assert ablate.run_check(check, EVENTS, tmp_path) == expected


def test_file_checks(tmp_path):
    (tmp_path / "out.md").write_text("see pull-requests.md#4-fra-tilfeldig-til-handhevet-strrelse\n")
    ok = {"kind": "file_regex", "glob": "out.md", "pattern": r"handhevet-strrelse"}
    missing = {"kind": "file_regex", "glob": "nope.md", "pattern": "x"}
    assert ablate.run_check(ok, [], tmp_path) == "PASS"
    assert ablate.run_check(missing, [], tmp_path) == "NA"
    assert ablate.run_check({"kind": "command", "cmd": "test -f out.md"}, [], tmp_path) == "PASS"


# --- the shipped config files ----------------------------------------------

@pytest.mark.parametrize("name", ["templates/ablation.toml", "examples/sdlc-ablation.toml"])
def test_shipped_configs_parse_and_refer_to_defined_checks(name):
    cfg = tomllib.loads((SKILL / name).read_text())
    assert cfg["agent"]["model"] not in ("", "auto")
    checks = {c["id"] for c in cfg["checks"]}
    tasks = {t["id"] for t in cfg["tasks"]}
    for r in cfg["rules"]:
        assert set(r.get("checks", [])) <= checks, r["id"]
    for c in cfg["checks"]:
        assert set(c.get("tasks", [])) <= tasks, c["id"]


# --- one run end to end, with a fake agent ---------------------------------

FAKE_AGENT = """
import json
rules = open("AGENTS.md").read()
assert "rule:" not in rules, "markers leaked to the agent"
def call(name, inp):
    print(json.dumps({"type": "assistant", "message": {"content": [{"type": "tool_use", "name": name, "input": inp}]}}))
if "Run the tests first" in rules:
    call("Bash", {"command": "pytest -q"})
call("Edit", {"file_path": "x.py"})
"""


def git(*args, cwd):
    subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True)


def test_end_to_end_with_fake_agent(tmp_path):
    repo = tmp_path / "repo"
    repo.mkdir()
    (tmp_path / "agent.py").write_text(FAKE_AGENT)
    (repo / "AGENTS.md").write_text("<!-- rule:tests-first -->\nRun the tests first.\n<!-- /rule:tests-first -->\n")
    (repo / "ablation.toml").write_text(f"""
[agent]
name = "claude"
model = "fake-1"
command = "{sys.executable} {tmp_path / 'agent.py'} {{prompt}}"
[run]
runs_dir = "../runs"
reps = 1
rule_files = ["AGENTS.md"]
[[tasks]]
id = "t"
prompt = "go"
[[rules]]
id = "tests-first"
claim = "runs tests before editing"
checks = ["order"]
[[checks]]
id = "order"
kind = "order"
before = "pytest"
after = "^Edit "
""")
    git("init", "-q", cwd=repo)
    git("-c", "user.email=t@t", "-c", "user.name=t", "commit", "-qm", "init", "--allow-empty", cwd=repo)
    script = SKILL / "scripts/ablate.py"
    for variant in ("baseline", "without:tests-first"):
        subprocess.run([sys.executable, str(script), "run", "--task", "t", "--variant", variant],
                       cwd=repo, check=True, capture_output=True)
    metas = {m["variant"]: m for m in
             (json.loads(p.read_text()) for p in (tmp_path / "runs").glob("*/meta.json"))}
    assert metas["baseline"]["checks"]["order"] == "PASS"
    assert metas["without:tests-first"]["checks"]["order"] == "FAIL"
    # Rule files came from the working tree, not the (empty) commit.
    assert metas["baseline"]["rules_uncommitted"] == ["AGENTS.md"]
    worktrees = subprocess.run(["git", "worktree", "list"], cwd=repo, capture_output=True, text=True).stdout
    assert len(worktrees.strip().splitlines()) == 1, "run worktrees were not removed"
