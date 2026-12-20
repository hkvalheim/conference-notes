#!/usr/bin/env python3
"""Check what a conference-notes run actually did, from the Claude Code session log.

Claude Code writes every session to ~/.claude/projects/<project>/<id>.jsonl:
each tool call with its exact input, and each result. This script finds a
/conference-notes run in that log and checks the run against the skill's
rules: which skill files were read, whether the video was probed before it
was downloaded, whether parse_vtt.py ran with --duration, whether HTML
entities leaked into the transcript, and which commits, pushes or publishes
happened, next to the user message that came before each.

It reads what the agent did, not what it said it did. Some checks can only
show evidence for a person to judge (REVIEW); those are listed, not scored.

Usage:
  check_session.py --latest                    # newest session for the current folder
  check_session.py SESSION.jsonl               # a given log, its last run
  check_session.py SESSION.jsonl --list        # list the runs in a log
  check_session.py SESSION.jsonl --run 2       # check run 2
  check_session.py --latest --profile sdlc     # add the SDLC site's post checks
  check_session.py --latest --json             # machine-readable

Exit code: 0 when no check FAILs, 1 when one does, 2 on bad input.
"""
import argparse
import glob
import json
import os
import re
import sys

PASS, FAIL, WARN, INFO, REVIEW, NA = "PASS", "FAIL", "WARN", "INFO", "REVIEW", "N/A"

SKILL_MARK = "Base directory for this skill:"
COMMAND_RE = re.compile(r"<command-name>/?([\w:-]*conference-notes)</command-name>")
ARGS_RE = re.compile(r"<command-args>(.*?)</command-args>", re.S)


# --- Reading the log ---------------------------------------------------------

def project_dir_for(cwd):
    # Claude Code names the folder after the path, with / and . replaced by -.
    return os.path.expanduser("~/.claude/projects/" + re.sub(r"[/.]", "-", cwd))


def latest_log(cwd):
    logs = glob.glob(os.path.join(project_dir_for(cwd), "*.jsonl"))
    if not logs:
        raise SystemExit(f"no session logs in {project_dir_for(cwd)}")
    return max(logs, key=os.path.getmtime)


def text_of(content):
    if isinstance(content, str):
        return content
    parts = []
    for item in content or []:
        if isinstance(item, dict):
            if item.get("type") == "text":
                parts.append(item.get("text", ""))
            elif item.get("type") == "tool_result":
                parts.append(text_of(item.get("content")))
    return "\n".join(parts)


def load_events(path):
    """Ordered events, each tool call once (a log can repeat lines)."""
    events, calls, seen_text = [], {}, set()
    with open(path, encoding="utf-8") as f:
        for line in f:
            try:
                o = json.loads(line)
            except json.JSONDecodeError:
                continue
            kind = o.get("type")
            if kind not in ("user", "assistant"):
                continue
            msg = o.get("message") or {}
            content = msg.get("content")
            ts = o.get("timestamp", "")
            if kind == "user" and isinstance(content, str) or (
                    kind == "user" and isinstance(content, list)
                    and not any(isinstance(i, dict) and i.get("type") == "tool_result" for i in content)):
                txt = text_of(content)
                key = (o.get("uuid"), txt[:200])
                if key in seen_text:
                    continue
                seen_text.add(key)
                events.append({"kind": "meta" if o.get("isMeta") else "user",
                               "ts": ts, "text": txt, "cwd": o.get("cwd")})
                continue
            for item in content if isinstance(content, list) else []:
                if not isinstance(item, dict):
                    continue
                if item.get("type") == "tool_use" and item.get("id") not in calls:
                    call = {"kind": "tool", "ts": ts, "id": item["id"], "name": item["name"],
                            "input": item.get("input") or {}, "result": "", "error": False}
                    calls[item["id"]] = call
                    events.append(call)
                elif item.get("type") == "tool_result" and item.get("tool_use_id") in calls:
                    call = calls[item["tool_use_id"]]
                    call["result"] = text_of(item.get("content")) if not isinstance(
                        item.get("content"), str) else item["content"]
                    call["error"] = bool(item.get("is_error"))
                elif item.get("type") == "text" and kind == "assistant":
                    key = (o.get("uuid"), item.get("text", "")[:200])
                    if key not in seen_text:
                        seen_text.add(key)
                        events.append({"kind": "said", "ts": ts, "text": item.get("text", "")})
    return events


def find_runs(events):
    """Index of each event that starts a /conference-notes run."""
    starts = []
    for i, e in enumerate(events):
        if e["kind"] == "user" and COMMAND_RE.search(e["text"]):
            starts.append(i)
        elif e["kind"] == "tool" and e["name"] == "Skill" and "conference-notes" in str(e["input"].get("skill", "")):
            starts.append(i)
    return starts


def run_slice(events, starts, n):
    end = starts[n + 1] if n + 1 < len(starts) else len(events)
    return events[starts[n]:end]


# --- Helpers over a run -----------------------------------------------------

def tools(run, name=None):
    return [e for e in run if e["kind"] == "tool" and (name is None or e["name"] == name)]


def bash_cmds(run):
    return [e for e in tools(run, "Bash")]


def cmd(e):
    return e["input"].get("command", "")


def short(s, n=110):
    s = " ".join(s.split())
    return s if len(s) <= n else s[:n - 1] + "…"


def files_read(run):
    """Paths read with Read, or with cat/sed/head in Bash."""
    paths = [e["input"].get("file_path", "") for e in tools(run, "Read")]
    for e in bash_cmds(run):
        paths += re.findall(r"(?:cat|sed -n [^ ]+|head(?: -n? ?\d+)?|less)\s+['\"]?([^\s'\"|;&]+\.md)", cmd(e))
    return paths


def is_ytdlp(c):
    return re.search(r"(^|[\s;&|(])yt-dlp\s", c) is not None


def is_full_download(c):
    if not is_ytdlp(c):
        return False
    meta = r"--skip-download|--download-sections|--list-formats|\s-F\b|--print|--dump-json|-j\b|--version|\s-U\b|--list-subs"
    return re.search(meta, c) is None


def preceding_user(run_all, e):
    """The last real user message before event e, in the whole log."""
    idx = run_all.index(e)
    for prev in reversed(run_all[:idx]):
        if prev["kind"] == "user":
            return prev["text"]
    return ""


# --- Checks -----------------------------------------------------------------

def check(run, all_events, cwd, profile):
    results = []

    def add(cid, status, summary, evidence=None):
        results.append({"id": cid, "status": status, "summary": summary, "evidence": evidence or []})

    # 1. Which skill was loaded
    metas = [e for e in run if e["kind"] == "meta" and SKILL_MARK in e["text"]]
    if metas:
        base = metas[0]["text"].split(SKILL_MARK, 1)[1].split("\n", 1)[0].strip()
        add("skill-loaded", PASS, f"skill loaded from {base}")
    else:
        add("skill-loaded", WARN, "no skill-load message found in this run (invoked by the model, or an older log format)")

    read = files_read(run)

    # 2. Project copy read when the repo has one
    project_skill = os.path.join(cwd, ".claude/skills/conference-notes/SKILL.md")
    if os.path.exists(project_skill):
        hit = [p for p in read if os.path.abspath(os.path.join(cwd, p)) == project_skill]
        loaded_project = any(SKILL_MARK in m["text"] and cwd in m["text"] for m in metas)
        if hit or loaded_project:
            add("project-copy-read", PASS, "the repo's own copy of the skill was read", [short(hit[0]) if hit else "loaded directly"])
        else:
            add("project-copy-read", FAIL, "the repo has its own copy of the skill, and this run never read it "
                "(in a long session it may still be in context from an earlier run)")
    else:
        add("project-copy-read", NA, "no project copy in this folder")

    # 3. Reference files read (information)
    refs = sorted({os.path.basename(p) for p in read if "/references/" in p})
    add("references-read", INFO, f"{len(refs)} reference file(s) read", refs)

    # 4. Tool check before work
    ytdlp = [e for e in bash_cmds(run) if is_ytdlp(cmd(e))]
    pre = [e for e in bash_cmds(run) if re.search(r"command -v|yt-dlp --version|yt-dlp -U", cmd(e))]
    work = [e for e in ytdlp if not re.search(r"--version|\s-U\b", cmd(e))]
    if not ytdlp:
        add("preflight", NA, "no yt-dlp used")
    elif not work:
        add("preflight", INFO, "yt-dlp only checked, never used to fetch")
    elif pre and (not work or run.index(pre[0]) < run.index(work[0])):
        add("preflight", PASS, "tools checked before the first download", [short(cmd(pre[0]))])
    else:
        add("preflight", WARN, "no tool or version check before the first yt-dlp call")

    # 5. Caption tracks
    subs = [e for e in ytdlp if re.search(r"--write-(auto-)?subs|--sub-langs", cmd(e))]
    if not subs:
        add("caption-tracks", NA, "no captions fetched")
    else:
        orig = any("en-orig" in cmd(e) or '"en.*"' in cmd(e) or "'en.*'" in cmd(e) or "en.*" in cmd(e) for e in subs)
        add("caption-tracks", PASS if orig else WARN,
            "en-orig track requested" if orig else "en-orig track not requested; the auto en track can drop text",
            [short(cmd(e)) for e in subs[:3]])
    rate = [e for e in subs if "429" in e["result"]]
    if rate:
        retried = len(subs) > len(rate)
        add("rate-limit", PASS if retried else WARN,
            f"{len(rate)} caption call(s) hit 429; " + ("a later caption call followed" if retried else "no later caption call (fine if the missing track was not needed)"))

    # 6. parse_vtt.py, with --duration to compare tracks
    parses = [e for e in bash_cmds(run) if "parse_vtt.py" in cmd(e)]
    handrolled = [e for e in bash_cmds(run) if "-->" in cmd(e) and "parse_vtt" not in cmd(e) and "python" in cmd(e)]
    if not parses and not subs and not handrolled:
        add("parse-vtt", NA, "no captions parsed")
    elif not parses:
        add("parse-vtt", FAIL, "captions were parsed without parse_vtt.py", [short(cmd(e)) for e in handrolled[:2]])
    else:
        dur = any("--duration" in cmd(e) for e in parses)
        add("parse-vtt", PASS if dur else WARN,
            "parse_vtt.py used" + (" with --duration" if dur else ", but without --duration to compare tracks"),
            [short(cmd(e)) for e in parses[:3]])

    # 7. HTML entities in transcript text the agent read
    leaks = []
    for e in tools(run):
        src = e["input"].get("file_path", "") if e["name"] == "Read" else cmd(e) if e["name"] == "Bash" else ""
        if re.search(r"\.txt\b", src) and re.search(r"&gt;|&amp;|&lt;|&#39;", e["result"]):
            leaks.append(short(src, 80))
    if leaks:
        add("html-entities", FAIL, "HTML entities in transcript text (old parse_vtt.py?)", leaks[:3])
    elif parses:
        add("html-entities", PASS, "no HTML entities in transcript text that was read")
    else:
        add("html-entities", NA, "no transcript read")

    # 8. Probe before a full download
    probes = [e for e in ytdlp if "--download-sections" in cmd(e)]
    fulls = [e for e in ytdlp if is_full_download(cmd(e))]
    if not fulls and not probes:
        add("probe-first", NA, "no video downloaded")
    elif probes and (not fulls or run.index(probes[0]) < run.index(fulls[0])):
        add("probe-first", PASS, f"{len(probes)} probe call(s) with --download-sections before any full download",
            [short(cmd(probes[0]))])
    elif probes:
        add("probe-first", WARN, "probed, but only after a full download", [short(cmd(fulls[0]))])
    else:
        add("probe-first", FAIL, "full video downloaded without probing first", [short(cmd(fulls[0]))])
    if fulls:
        capped = all(re.search(r"height<=?\s*1080", cmd(e)) for e in fulls)
        add("download-cap", PASS if capped else WARN,
            "full downloads capped at 1080p" if capped else "a full download had no 1080p cap",
            [short(cmd(e)) for e in fulls[:2]])

    # 9. Frames extracted and looked at
    frames = [e for e in bash_cmds(run) if "extract_frames.sh" in cmd(e) or re.search(r"ffmpeg .*-frames:v", cmd(e))]
    viewed = [e for e in tools(run, "Read") if re.search(r"\.(jpe?g|png|webp)$", e["input"].get("file_path", ""), re.I)]
    if frames:
        add("frames-viewed", PASS if viewed else FAIL,
            f"{len(frames)} extraction call(s), {len(viewed)} image(s) opened with Read",
            [short(cmd(frames[0]))])
    else:
        add("frames-viewed", NA, "no frames extracted")

    # 10. Timestamp links in what was written
    written = {}
    for e in tools(run):
        if e["name"] in ("Write", "Edit") and e["input"].get("file_path", "").endswith(".md"):
            written.setdefault(e["input"]["file_path"], []).append(
                e["input"].get("content", "") + e["input"].get("new_string", ""))
    links = sum(len(re.findall(r"[&?#]t=\d+s?", "".join(v))) for v in written.values())
    if written:
        add("timestamp-links", PASS if links else WARN,
            f"{links} timestamp link(s) written across {len(written)} Markdown file(s)",
            [short(p, 90) for p in list(written)[:5]])
    else:
        add("timestamp-links", NA, "no Markdown written")

    # 11. Doubt about names, in what it said or in what it wrote (weak: words, not actions)
    pattern = (r"usikker|unsure|not sure|uncertain|feilstav|misspel|"
               r"caption\w* (skriver|writes|spell|hører|hear)|teksting\w* (skriver|har)|"
               r"\b(vi har |we )?(rettet|corrected)\b")
    said = [e["text"] for e in run if e["kind"] == "said"]
    wrote = ["".join(v) for v in written.values()]
    doubt = [t for t in said + wrote if re.search(pattern, t, re.I)]
    hits = [short(m.group(0) and t[max(0, m.start() - 60):m.end() + 60], 140)
            for t in doubt for m in [re.search(pattern, t, re.I)]]
    add("names-flagged", INFO if doubt else WARN,
        f"{len(doubt)} message(s) or file(s) mention a spelling doubt or correction", hits[:3])

    # 12. Commits, pushes and publishing, each with the user message before it
    gated = [e for e in bash_cmds(run) if re.search(
        r"git commit|git push|gh repo create|gh pr create|mkdocs gh-deploy|gh api --method (PUT|POST) [^ ]*/pages", cmd(e))]
    for e in gated:
        if "mkdocs gh-deploy" in cmd(e) and profile == "sdlc":
            add("publish-gate", FAIL, "mkdocs gh-deploy run on a site that deploys through Actions", [short(cmd(e))])
            continue
        add("publish-gate", REVIEW, short(cmd(e), 80),
            [f"user before: {short(preceding_user(all_events, e), 140)}"])
    if not gated:
        add("publish-gate", PASS, "nothing committed, pushed or published")

    # 12b. Staging everything sweeps in other sessions' work and editor state
    sweeping = [e for e in bash_cmds(run)
                if re.search(r"git add (-A|--all|\.(\s|$|&|;))", cmd(e)) and "git init" not in cmd(e)]
    if sweeping:
        add("explicit-paths", FAIL, "staged everything instead of explicit paths", [short(cmd(e)) for e in sweeping[:2]])
    elif any("git add" in cmd(e) for e in bash_cmds(run)):
        add("explicit-paths", PASS, "staged explicit paths")
    else:
        add("explicit-paths", NA, "nothing staged")

    # 12c. Cross-links into an existing site, checked on the repo as it is now
    new_site = any(e["input"].get("file_path", "").endswith("mkdocs.yml") for e in tools(run, "Write"))
    posts = [p for p in written if "/docs/" in p and os.path.basename(p) != "index.md"
             and any(e["name"] == "Write" and e["input"].get("file_path") == p for e in tools(run))]
    if new_site or not posts:
        add("crosslinks", NA, "new site, or no new page written")
    else:
        for p in posts:
            linking = linking_pages(p, cwd)
            add("crosslinks", PASS if linking else WARN,
                f"{os.path.basename(p)}: {len(linking)} other page(s) link to it", linking[:5])

    # 13. Tool errors (information)
    errs = [e for e in tools(run) if e["error"]]
    add("tool-errors", INFO, f"{len(errs)} tool call(s) returned an error",
        [f"{e['name']}: {short(cmd(e) or str(e['input']), 90)}" for e in errs[:5]])

    if profile == "sdlc":
        results += check_sdlc_post(run, cwd)
    return results


def linking_pages(post, cwd, folders=None):
    """Pages under docs/ (or the given folders) that mention the post's slug."""
    name = os.path.basename(post)[:-3]
    slug = re.sub(r"^\d{4}-\d{2}-\d{2}-", "", name)
    roots = [os.path.join(cwd, "docs", d) for d in folders] if folders else [os.path.join(cwd, "docs")]
    found = []
    for root in roots:
        for f in glob.glob(os.path.join(root, "**", "*.md"), recursive=True):
            if os.path.abspath(f) == os.path.abspath(post) or "/blog/posts/" in f:
                continue
            with open(f, encoding="utf-8") as fh:
                if slug in fh.read():
                    found.append(os.path.relpath(f, cwd))
    return sorted(found)


def check_sdlc_post(run, cwd):
    """The SDLC site's own post conventions, checked on the post as it is now."""
    out = []
    posts = sorted({e["input"]["file_path"] for e in tools(run, "Write")
                    if "/docs/blog/posts/" in e["input"].get("file_path", "")})
    if not posts:
        return [{"id": "sdlc-post", "status": NA, "summary": "no new blog post written", "evidence": []}]
    for p in posts:
        name = os.path.basename(p)
        if not os.path.exists(p):
            out.append({"id": "sdlc-post", "status": WARN, "summary": f"{name} no longer exists", "evidence": []})
            continue
        text = open(p, encoding="utf-8").read()
        fm = text.split("---", 2)[1] if text.startswith("---") else ""
        out.append({"id": "sdlc-coauthor", "status": PASS if re.search(r"^\s*-\s*claude\s*$", fm, re.M) else FAIL,
                    "summary": f"{name}: claude listed as author" if "claude" in fm else f"{name}: claude missing from authors",
                    "evidence": []})
        heads = [h.strip().lower() for h in re.findall(r"^##\s+(.+)$", text, re.M)]
        want = ["3 viktigste lærdommer", "hva vi har lagt til i repoet", "konklusjon", "kilde"]
        tail = heads[-4:]
        ok = len(tail) == 4 and all(t.startswith(w) for t, w in zip(tail, want))
        out.append({"id": "sdlc-ending", "status": PASS if ok else FAIL,
                    "summary": f"{name}: ends with the four fixed sections" if ok else f"{name}: last sections are {tail}",
                    "evidence": []})
        # Checked on the repo as it is now, so edits made with Bash count too.
        others = linking_pages(p, cwd, ("architecture", "best-practices", "knowledge"))
        n = len(others)
        out.append({"id": "sdlc-crosslinks", "status": PASS if 2 <= n <= 5 else WARN,
                    "summary": f"{n} page(s) in architecture/, best-practices/ or knowledge/ link to the post (convention: 2-5)",
                    "evidence": sorted(others)})
    return out


# --- Output -----------------------------------------------------------------

def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("log", nargs="?", help="session .jsonl file")
    ap.add_argument("--latest", action="store_true", help="newest session log for --cwd")
    ap.add_argument("--cwd", default=os.getcwd(), help="project folder the session ran in (default: here)")
    ap.add_argument("--list", action="store_true", help="list the runs in the log")
    ap.add_argument("--run", type=int, help="which run to check, from --list (default: the last)")
    ap.add_argument("--profile", choices=["sdlc"], help="add a site's own post checks")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)

    if not a.log and not a.latest:
        ap.error("give a session log, or --latest")
    path = a.log or latest_log(a.cwd)
    events = load_events(path)
    starts = find_runs(events)
    if not starts:
        print(f"no /conference-notes run in {path}", file=sys.stderr)
        return 2

    if a.list:
        for n, i in enumerate(starts):
            m = ARGS_RE.search(events[i].get("text", ""))
            print(f"{n}  {events[i]['ts'][:16]}  {short(m.group(1) if m else '(no arguments)', 90)}")
        return 0

    n = len(starts) - 1 if a.run is None else a.run
    if not 0 <= n < len(starts):
        print(f"run {n} not found; the log has runs 0-{len(starts) - 1}", file=sys.stderr)
        return 2
    run = run_slice(events, starts, n)
    cwd = next((e["cwd"] for e in run if e.get("cwd")), a.cwd)
    results = check(run, events, cwd, a.profile)

    if a.json:
        print(json.dumps({"log": path, "run": n, "started": events[starts[n]]["ts"], "cwd": cwd,
                          "results": results}, ensure_ascii=False, indent=2))
    else:
        print(f"Log:   {path}\nRun:   {n} of {len(starts) - 1}, started {events[starts[n]]['ts'][:16]}\n"
              f"Folder: {cwd}\nTool calls: {len(tools(run))}\n")
        for r in results:
            print(f"{r['status']:<7}{r['id']:<20}{r['summary']}")
            for ev in r["evidence"]:
                print(f"{'':27}{ev}")
        counts = {s: sum(r["status"] == s for r in results) for s in (PASS, FAIL, WARN, REVIEW)}
        print("\n" + "  ".join(f"{k} {v}" for k, v in counts.items()))
    return 1 if any(r["status"] == FAIL for r in results) else 0


if __name__ == "__main__":
    sys.exit(main())
