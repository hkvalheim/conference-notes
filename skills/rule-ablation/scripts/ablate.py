#!/usr/bin/env python3
"""Rule ablation runner: does a rule in the agent's instructions change what it does?

Rules are marked in the instruction files:

    <!-- rule:probe-first -->
    Probe a few frames before downloading the whole video.
    <!-- /rule:probe-first -->

Every run gets its own detached git worktree outside the repo. All markers are
stripped, so the agent never sees them. The ablated rule's text is deleted
everywhere it is marked. The agent runs headless, its event stream is saved,
and deterministic checks score the run. Nothing is pushed: the worktree is
removed after scoring.

    ablate.py plan                                  # rules, markers, checks: what is testable
    ablate.py run --task T --variant baseline       # all rules
    ablate.py run --task T --variant without:probe-first   # one rule removed
    ablate.py run --task T --variant floor          # every marked rule removed
    ablate.py run --task T --variant without:X --dry-run   # show what the agent would get, run nothing
    ablate.py report                                # pass rates and a verdict per rule

Config: ablation.toml in the repo root (see templates/). Python 3.11+, stdlib only.
"""
import argparse, datetime, fnmatch, glob, json, os, re, shlex, shutil, subprocess, sys, tomllib
from pathlib import Path

# A marker alone on its line takes the line with it; an inline marker takes only itself.
MARK = re.compile(r"^[ \t]*<!--\s*(/?)rule:([A-Za-z0-9_.-]+)\s*-->[ \t]*\n"
                  r"|<!--\s*(/?)rule:([A-Za-z0-9_.-]+)\s*-->", re.M)


def _mark(m):
    """(closing, rule_id) for either form of MARK."""
    if m.group(2):
        return m.group(1) == "/", m.group(2)
    return m.group(3) == "/", m.group(4)


def sh(cmd, cwd=None, check=True, **kw):
    return subprocess.run(cmd, cwd=cwd, check=check, text=True, capture_output=True, **kw)


def repo_root():
    return Path(sh(["git", "rev-parse", "--show-toplevel"]).stdout.strip())


def load_cfg(root):
    p = root / "ablation.toml"
    if not p.exists():
        sys.exit(f"No {p}. Copy templates/ablation.toml there and fill it in.")
    cfg = tomllib.loads(p.read_text())
    cfg.setdefault("run", {})
    for key in ("agent", "tasks", "rules", "checks"):
        if key not in cfg:
            sys.exit(f"ablation.toml is missing [{key}]")
    if not cfg["agent"].get("model") or cfg["agent"]["model"] == "auto":
        sys.exit("agent.model must be pinned. 'auto' lets the tool pick a different model per run.")
    return cfg


def rule_files(base):
    pats = CFG["run"].get("rule_files", ["AGENTS.md", "CLAUDE.md", ".github/**/*.md", ".claude/**/*.md"])
    out = set()
    for pat in pats:
        out.update(Path(p) for p in glob.glob(str(base / pat), recursive=True) if Path(p).is_file())
    return sorted(out)


def find_markers(text):
    """Return {rule_id: [(start, end), ...]} spans including the markers, or raise on bad nesting."""
    spans, open_ = {}, {}
    for m in MARK.finditer(text):
        closing, rid = _mark(m)
        if not closing:
            if rid in open_:
                raise ValueError(f"rule:{rid} opened twice")
            open_[rid] = m.start()
        else:
            if rid not in open_:
                raise ValueError(f"/rule:{rid} without an opening marker")
            spans.setdefault(rid, []).append((open_.pop(rid), m.end()))
    if open_:
        raise ValueError(f"unclosed markers: {', '.join(open_)}")
    return spans


def transform(text, remove):
    """Delete the spans of rules in `remove`, then strip every remaining marker."""
    spans = find_markers(text)
    cut = sorted((s, e) for rid in remove for (s, e) in spans.get(rid, []))
    out, pos = [], 0
    for s, e in cut:
        if s < pos:
            continue  # nested inside a span already cut
        out.append(text[pos:s]); pos = e
    out.append(text[pos:])
    return MARK.sub("", "".join(out))


def marked_rules(base):
    found = {}
    for f in rule_files(base):
        try:
            for rid, sp in find_markers(f.read_text()).items():
                found.setdefault(rid, []).append((str(f.relative_to(base)), len(sp)))
        except ValueError as e:
            sys.exit(f"{f}: {e}")
    return found


# ---------- events: normalise each agent's stream to (tool, text) ----------

def events_claude(lines):
    for o in lines:
        if o.get("type") == "assistant":
            for b in o.get("message", {}).get("content", []):
                if b.get("type") == "tool_use":
                    yield b.get("name", ""), json.dumps(b.get("input", {}), ensure_ascii=False)


def events_copilot(lines):
    # Untested against tool events: built from the JSONL envelope of Copilot CLI 1.0.114.
    # Check a real stream and adjust the keys if needed.
    for o in lines:
        t, d = o.get("type", ""), o.get("data", {}) or {}
        if "tool" in t and t.endswith(("start", "execution_start", "call")):
            name = d.get("toolName") or d.get("name") or t
            args = d.get("arguments") or d.get("args") or d.get("input") or {}
            yield name, json.dumps(args, ensure_ascii=False)


PARSERS = {"claude": events_claude, "copilot": events_copilot}


def load_events(path):
    lines = []
    for l in Path(path).read_text(errors="replace").splitlines():
        try:
            lines.append(json.loads(l))
        except json.JSONDecodeError:
            pass
    return list(PARSERS[CFG["agent"].get("name", "claude")](lines))


# ---------- checks ----------

def run_check(c, events, wt):
    kind = c["kind"]
    calls = [f"{n} {t}" for n, t in events]
    if kind == "tool_regex":  # some tool call matches `pattern`
        hit = any(re.search(c["pattern"], x) for x in calls)
        return "PASS" if hit == (c.get("expect", "present") == "present") else "FAIL"
    if kind == "order":  # first match of `before` comes before first match of `after`
        ib = next((i for i, x in enumerate(calls) if re.search(c["before"], x)), None)
        ia = next((i for i, x in enumerate(calls) if re.search(c["after"], x)), None)
        if ia is None:
            return "NA"  # the step the rule guards never happened
        return "PASS" if ib is not None and ib < ia else "FAIL"
    if kind == "file_regex":  # a file in the worktree matches
        files = [p for p in glob.glob(str(wt / c["glob"]), recursive=True) if Path(p).is_file()]
        if not files:
            return "NA"
        hit = any(re.search(c["pattern"], Path(p).read_text(errors="replace")) for p in files)
        return "PASS" if hit == (c.get("expect", "present") == "present") else "FAIL"
    if kind == "command":  # shell command in the worktree, exit 0 = PASS
        r = subprocess.run(c["cmd"], shell=True, cwd=wt, capture_output=True, text=True)
        return "PASS" if r.returncode == 0 else "FAIL"
    raise ValueError(f"unknown check kind {kind}")


# ---------- commands ----------

def cmd_plan(_):
    marks = marked_rules(ROOT)
    conf = {r["id"]: r for r in CFG["rules"]}
    checks = {c["id"] for c in CFG["checks"]}
    print(f"{'rule':24} {'marked':8} checks")
    for rid in sorted(set(marks) | set(conf)):
        where = "\n" + "".join(f"{'':26}{f} ×{n}\n" for f, n in marks.get(rid, [])) if rid in marks else ""
        count = str(sum(n for _, n in marks.get(rid, []))) if rid in marks else "NOT MARKED"
        cs = conf.get(rid, {}).get("checks", [])
        miss = [c for c in cs if c not in checks]
        state = ", ".join(cs) if cs else "NO CHECK: not testable yet"
        if rid not in conf:
            state = "NOT IN ablation.toml"
        if miss:
            state += f"  (undefined: {', '.join(miss)})"
        dup = " DUPLICATED" if sum(n for _, n in marks.get(rid, [])) > 1 else ""
        print(f"{rid:24} {count:8} {state}{dup}{where}".rstrip())


def cmd_run(a):
    tasks = {t["id"]: t for t in CFG["tasks"]}
    if a.task not in tasks:
        sys.exit(f"unknown task {a.task}; have {', '.join(tasks)}")
    task = tasks[a.task]
    base = sh(["git", "rev-parse", CFG["run"].get("base", "HEAD")], cwd=ROOT).stdout.strip()
    marks = marked_rules(ROOT)
    if a.variant == "baseline":
        remove = set()
    elif a.variant == "floor":
        remove = set(marks)
    elif a.variant.startswith("without:"):
        remove = set(a.variant[len("without:"):].split(","))
        unknown = remove - set(marks)
        if unknown:
            sys.exit(f"not marked in the rule files: {', '.join(unknown)}")
    else:
        sys.exit("variant is baseline, floor, or without:RULE[,RULE]")
    runs = Path(CFG["run"].get("runs_dir", f"../{ROOT.name}-ablation-runs")).expanduser()
    runs = (ROOT / runs).resolve() if not runs.is_absolute() else runs
    runs.mkdir(parents=True, exist_ok=True)
    lock = runs / ".lock"
    try:
        fd = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        os.write(fd, str(os.getpid()).encode()); os.close(fd)
    except FileExistsError:
        sys.exit(f"{lock} exists: another ablation run is going. Delete it if that run is dead.")
    try:
        for rep in range(1, (a.reps or CFG["run"].get("reps", 3)) + 1):
            one_run(task, a.variant, remove, rep, base, runs, a.dry_run)
            if a.dry_run:
                break
    finally:
        lock.unlink(missing_ok=True)


def one_run(task, variant, remove, rep, base, runs, dry=False):
    stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
    # A neutral name: agents behave differently when they notice they are being tested.
    rid = f"{stamp}-{abs(hash((task['id'], variant, rep))) % 10**6:06d}"
    out = runs / rid
    out.mkdir()
    wt = runs / f"wt-{rid}"
    sh(["git", "worktree", "add", "--detach", str(wt), base], cwd=ROOT)
    try:
        # Rule files come from the working tree, so markers and edits to rules
        # can be tried without committing them. Everything else is the base commit.
        dirty = []
        for f in rule_files(ROOT):
            rel = f.relative_to(ROOT)
            if not (wt / rel).exists() or (wt / rel).read_text() != f.read_text():
                dirty.append(str(rel))
            (wt / rel).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(f, wt / rel)
        for f in rule_files(wt):
            f.write_text(transform(f.read_text(), remove))
        # The agent must not see the test: drop the config and the ledger.
        for hidden in ("ablation.toml", "ablation"):
            p = wt / hidden
            shutil.rmtree(p) if p.is_dir() else p.unlink(missing_ok=True)
        if task.get("setup"):
            sh(task["setup"], cwd=wt, shell=True)
        agent = CFG["agent"]
        cmd = agent["command"].format(prompt=shlex.quote(task["prompt"]), model=shlex.quote(agent["model"]))
        meta = {"task": task["id"], "variant": variant, "removed": sorted(remove), "rep": rep,
                "base": base, "model": agent["model"], "agent": agent.get("name", "claude"),
                "command": cmd, "rules_uncommitted": dirty, "start": datetime.datetime.now().isoformat(timespec="seconds")}
        if dry:
            print(f"DRY RUN {task['id']} {variant}: removed {sorted(remove) or 'nothing'}")
            print("rule files changed from base:", ", ".join(dirty) or "none")
            print(sh(["git", "diff", "--stat"], cwd=wt, check=False).stdout)
            print(sh(["git", "diff", "-U0"], cwd=wt, check=False).stdout[:4000])
            print("would run:", cmd)
            out.rmdir()
            return
        ver = subprocess.run(agent.get("version_cmd", "true"), shell=True, capture_output=True, text=True)
        meta["agent_version"] = ver.stdout.strip()
        print(f"[{rid}] {task['id']} {variant} rep {rep} ...", flush=True)
        with open(out / "events.jsonl", "w") as ev, open(out / "stderr.txt", "w") as er:
            try:
                p = subprocess.run(cmd, shell=True, cwd=wt, stdout=ev, stderr=er,
                                   timeout=60 * CFG["run"].get("timeout_min", 30))
                meta["exit"] = p.returncode
            except subprocess.TimeoutExpired:
                meta["exit"] = "timeout"
        meta["end"] = datetime.datetime.now().isoformat(timespec="seconds")
        events = load_events(out / "events.jsonl")
        meta["tool_calls"] = len(events)
        checks = {c["id"]: c for c in CFG["checks"]}
        # A check with `tasks = [...]` only applies to those tasks; elsewhere it is NA.
        meta["checks"] = {cid: (run_check(c, events, wt) if task["id"] in c.get("tasks", [task["id"]]) else "NA")
                          for cid, c in checks.items()}
        (out / "diff.patch").write_text(sh(["git", "diff"], cwd=wt, check=False).stdout)
        for pat in task.get("artifacts", []):
            for p in glob.glob(str(wt / pat), recursive=True):
                dst = out / "artifacts" / Path(p).relative_to(wt)
                dst.parent.mkdir(parents=True, exist_ok=True)
                if Path(p).is_file():
                    shutil.copy2(p, dst)
        (out / "meta.json").write_text(json.dumps(meta, indent=2, ensure_ascii=False))
        print(f"[{rid}] exit={meta['exit']} calls={len(events)} "
              + " ".join(f"{k}={v}" for k, v in meta["checks"].items()), flush=True)
    finally:
        sh(["git", "worktree", "remove", "--force", str(wt)], cwd=ROOT, check=False)


def cmd_report(a):
    runs = Path(CFG["run"].get("runs_dir", f"../{ROOT.name}-ablation-runs")).expanduser()
    runs = (ROOT / runs).resolve() if not runs.is_absolute() else runs
    metas = [json.loads(p.read_text()) for p in sorted(runs.glob("*/meta.json"))]
    if a.task:
        metas = [m for m in metas if m["task"] == a.task]
    if not metas:
        sys.exit("no runs yet")

    def rate(variant, cid):
        rs = [m["checks"].get(cid) for m in metas if m["variant"] == variant and m["model"] == CFG["agent"]["model"]]
        rs = [r for r in rs if r in ("PASS", "FAIL")]
        return (sum(r == "PASS" for r in rs), len(rs))

    variants = sorted({m["variant"] for m in metas}, key=lambda v: (v != "baseline", v))
    cids = [c["id"] for c in CFG["checks"]]
    print(f"model {CFG['agent']['model']}   PASS/scored runs per variant\n")
    print(f"{'check':24}" + "".join(f"{v[:22]:>24}" for v in variants))
    for cid in cids:
        print(f"{cid:24}" + "".join(f"{'%d/%d' % rate(v, cid):>24}" for v in variants))
    print("\nVerdict per rule (its own checks, baseline vs that rule removed):")
    for r in CFG["rules"]:
        v = f"without:{r['id']}"
        if v not in variants or "baseline" not in variants:
            print(f"  {r['id']:26} not run"); continue
        for cid in r.get("checks", []):
            pb, nb = rate("baseline", cid); pw, nw = rate(v, cid)
            if min(nb, nw) < 3:
                verdict = "too few scored runs (need 3+ each)"
            else:
                d = pb / nb - pw / nw
                verdict = ("works: keep, and keep the check" if d >= 0.5 else
                           "harms: remove it" if d <= -0.5 else
                           "no measurable effect: remove, or move to a hook, lint or script" if abs(d) <= 0.2 else
                           "unclear: run more reps")
            print(f"  {r['id']:26} {cid:22} {pb}/{nb} -> {pw}/{nw}   {verdict}")


def main():
    global ROOT, CFG
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("plan")
    r = sub.add_parser("run"); r.add_argument("--task", required=True)
    r.add_argument("--variant", required=True); r.add_argument("--reps", type=int)
    r.add_argument("--dry-run", action="store_true", help="prepare one worktree, show the rule diff and the command, run nothing")
    rp = sub.add_parser("report"); rp.add_argument("--task")
    a = ap.parse_args()
    ROOT = repo_root(); CFG = load_cfg(ROOT)
    {"plan": cmd_plan, "run": cmd_run, "report": cmd_report}[a.cmd](a)


if __name__ == "__main__":
    main()
