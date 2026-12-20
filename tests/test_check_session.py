"""Tests for evals/check_session.py on small, made-up session logs."""
import importlib.util
import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("check_session", ROOT / "evals/check_session.py")
cs = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cs)


def write_log(path, cwd, calls, prompt="/conference-notes"):
    """calls: list of (tool name, input, result). Lines mimic Claude Code's JSONL."""
    rows = [
        {"type": "user", "uuid": "u0", "cwd": str(cwd), "timestamp": "2026-12-19T10:00:00Z",
         "message": {"role": "user", "content":
                     f"<command-name>{prompt}</command-name>\n<command-args>a talk</command-args>"}},
        {"type": "user", "uuid": "u1", "isMeta": True, "cwd": str(cwd), "timestamp": "2026-12-19T10:00:00Z",
         "message": {"role": "user", "content": [{"type": "text", "text":
                     "Base directory for this skill: /home/x/.claude/skills/conference-notes\n\n# Conference Notes"}]}},
    ]
    for n, (name, inp, result) in enumerate(calls):
        tid = f"t{n}"
        use = {"type": "assistant", "uuid": f"a{n}", "timestamp": f"2026-12-19T10:{n + 1:02d}:00Z",
               "message": {"role": "assistant", "content": [{"type": "tool_use", "id": tid, "name": name, "input": inp}]}}
        res = {"type": "user", "uuid": f"r{n}", "timestamp": f"2026-12-19T10:{n + 1:02d}:30Z",
               "message": {"role": "user", "content": [{"type": "tool_result", "tool_use_id": tid, "content": result}]}}
        rows += [use, use, res]  # the log can repeat a line; each call must count once
    path.write_text("\n".join(json.dumps(r) for r in rows) + "\n", encoding="utf-8")
    return path


def results(tmp_path, calls, **kw):
    log = write_log(tmp_path / "s.jsonl", tmp_path, calls)
    events = cs.load_events(str(log))
    starts = cs.find_runs(events)
    assert len(starts) == 1
    run = cs.run_slice(events, starts, 0)
    return {r["id"]: r for r in cs.check(run, events, str(tmp_path), kw.get("profile"))}


def test_good_run(tmp_path):
    r = results(tmp_path, [
        ("Bash", {"command": "yt-dlp --version"}, "2026.08.19"),
        ("Bash", {"command": 'yt-dlp --write-auto-subs --sub-langs "en,en-orig" --skip-download URL'}, "ok"),
        ("Bash", {"command": "python3 scripts/parse_vtt.py /tmp/t/ --duration 600"}, "[]"),
        ("Read", {"file_path": "/tmp/t/Talk.en-orig.txt"}, "[00:00:01] >> Hi & welcome"),
        ("Bash", {"command": 'yt-dlp -f "bv*[height<=480]" --download-sections "*300-302" URL'}, "ok"),
        ("Bash", {"command": 'yt-dlp -f "bv*[height<=1080]+ba/b[height<=1080]" URL'}, "ok"),
        ("Bash", {"command": "scripts/extract_frames.sh v.mp4 out 00:05:00"}, "ok"),
        ("Read", {"file_path": "/tmp/out/frame.jpg"}, "image"),
        ("Write", {"file_path": str(tmp_path / "docs/talk.md"), "content": "[▶](https://youtu.be/x?t=300s)"}, "ok"),
    ])
    assert r["preflight"]["status"] == "PASS"
    assert r["parse-vtt"]["status"] == "PASS"
    assert r["html-entities"]["status"] == "PASS"
    assert r["probe-first"]["status"] == "PASS"
    assert r["download-cap"]["status"] == "PASS"
    assert r["frames-viewed"]["status"] == "PASS"
    assert r["timestamp-links"]["status"] == "PASS"
    assert r["publish-gate"]["status"] == "PASS"


def test_old_behaviour_fails(tmp_path):
    r = results(tmp_path, [
        ("Bash", {"command": 'yt-dlp --write-auto-subs --sub-langs "en" --skip-download URL'}, "ok"),
        ("Bash", {"command": "python3 scripts/parse_vtt.py /tmp/t/"}, "[]"),
        ("Read", {"file_path": "/tmp/t/Talk.txt"}, "[00:00:01] &gt;&gt; Hi"),
        ("Bash", {"command": "yt-dlp -o v.mp4 URL"}, "ok"),
        ("Bash", {"command": "ffmpeg -ss 100 -i v.mp4 -frames:v 1 p.png"}, "ok"),
    ])
    assert r["html-entities"]["status"] == "FAIL"
    assert r["probe-first"]["status"] == "FAIL"
    assert r["download-cap"]["status"] == "WARN"
    assert r["frames-viewed"]["status"] == "FAIL"   # extracted, never looked at
    assert r["parse-vtt"]["status"] == "WARN"       # no --duration
    assert r["caption-tracks"]["status"] == "WARN"  # no en-orig


def test_project_copy_must_be_read_when_present(tmp_path):
    skill = tmp_path / ".claude/skills/conference-notes/SKILL.md"
    skill.parent.mkdir(parents=True)
    skill.write_text("x")
    assert results(tmp_path, [])["project-copy-read"]["status"] == "FAIL"
    r = results(tmp_path, [("Read", {"file_path": str(skill)}, "x")])
    assert r["project-copy-read"]["status"] == "PASS"


def test_gh_deploy_fails_on_sdlc_profile(tmp_path):
    r = results(tmp_path, [("Bash", {"command": "mkdocs gh-deploy --force"}, "ok")], profile="sdlc")
    assert r["publish-gate"]["status"] == "FAIL"


def test_commit_is_shown_with_the_user_message_before_it(tmp_path):
    r = results(tmp_path, [("Bash", {"command": "git commit -m x"}, "ok")])
    assert r["publish-gate"]["status"] == "REVIEW"
    assert "conference-notes" in r["publish-gate"]["evidence"][0]


def test_each_check_reports_once(tmp_path):
    # Empty run and a run with only a version check: no check may report twice.
    for calls in ([], [("Bash", {"command": "yt-dlp --version"}, "2026.08.19")]):
        log = write_log(tmp_path / "e.jsonl", tmp_path, calls)
        events = cs.load_events(str(log))
        run = cs.run_slice(events, cs.find_runs(events), 0)
        ids = [r["id"] for r in cs.check(run, events, str(tmp_path), None)]
        assert len(ids) == len(set(ids)), ids


def test_git_add_all_fails_but_new_site_template_does_not(tmp_path):
    r = results(tmp_path, [("Bash", {"command": "git add -A && git commit -m x"}, "ok")])
    assert r["explicit-paths"]["status"] == "FAIL"
    r = results(tmp_path, [("Bash", {"command": "git init && git add . && git commit -m x"}, "ok")])
    assert r["explicit-paths"]["status"] == "PASS"
    r = results(tmp_path, [("Bash", {"command": "git add docs/blog/posts/a.md docs/images/a/"}, "ok")])
    assert r["explicit-paths"]["status"] == "PASS"


def test_crosslinks_counted_from_the_repo(tmp_path):
    post = tmp_path / "docs/blog/posts/2026-12-20-my-talk.md"
    post.parent.mkdir(parents=True)
    post.write_text("# Talk")
    write = ("Write", {"file_path": str(post), "content": "# Talk"}, "ok")
    assert results(tmp_path, [write])["crosslinks"]["status"] == "WARN"
    (tmp_path / "docs/practices.md").write_text("See [the talk](blog/posts/2026-12-20-my-talk.md).")
    r = results(tmp_path, [write])
    assert r["crosslinks"]["status"] == "PASS"
    assert r["crosslinks"]["evidence"] == ["docs/practices.md"]
