# Testing the skill

A skill is instructions, not code, so it can't be unit-tested the usual way.
Two things can still go wrong when it changes: a rewrite can quietly drop a
rule that a real run once taught it, and an agent can read the rules and
still not follow them. The repository checks both, on three levels.

| Level | What it checks | Needs a model? | Runs |
|---|---|---|---|
| 1. Invariants | The skill's files: structure, and rules that must not disappear | No | In CI, on every pull request |
| 2. Golden tests | `parse_vtt.py` output on real caption formats | No | In CI, on every pull request |
| 3. Session check | What an agent actually did in a real run | Uses the log of a run you already made | By hand, after a run |

Levels 1 and 2 need no network either:

```bash
python3 -m pytest tests
```

## Level 1: invariants

`tests/test_skill_invariants.py` reads `SKILL.md` and its `references/` as
text and checks:

- **Structure,** against Anthropic's guidance for writing skills: `SKILL.md`
  stays under 500 lines, the `name` matches the folder, the `description`
  says when to use the skill, every relative link resolves, every reference
  file is linked from `SKILL.md`, and the scripts it names exist and can run.
- **Rules that must not disappear.** A list, `RULES`, holds 22 rules learned
  from real runs, each with a phrase that must still be found somewhere in
  the skill. Examples are choosing the `en-orig` caption track, reading a
  panel speaker's name tag at each quote, computing anchors instead of
  guessing them, and staging files by path instead of `git add -A`. If a
  rewrite drops one, the test names the rule that went missing.

## Level 2: golden tests

`tests/test_golden.py` runs `parse_vtt.py` on caption files in the formats
the skill meets in practice: YouTube's rolling auto-captions, `mlx-whisper`
output and a manually uploaded track. It compares the result with an
expected file, character for character. Each fixture guards something that
broke or could break, such as HTML entities like `&gt;&gt;` leaking into the
text, or a cue that crosses the one-hour mark.

The formats are copied from real files, but the text is written for the
tests, so the repository holds no third-party transcripts. When a change to
the parser is meant to change its output, regenerate the expected files and
read the diff before committing:

```bash
UPDATE_GOLDEN=1 python3 -m pytest tests/test_golden.py
```

## Level 3: checking a real run

Claude Code writes every session to a log under `~/.claude/projects/`: each
tool call with its exact input, and each result. `evals/check_session.py`
finds a `/conference-notes` run in that log and checks it against the skill's
rules. It reads what the agent did, not what it said it did.

```bash
# the newest session in this folder
python3 evals/check_session.py --latest
# the runs in one log
python3 evals/check_session.py SESSION.jsonl --list
# plus one site's own conventions
python3 evals/check_session.py --latest --profile sdlc
```

| Check | Passes when |
|---|---|
| `skill-loaded`, `project-copy-read`, `references-read` | The skill was loaded, a project-local copy was followed if there is one, and the references the job needs were read |
| `preflight` | Tools were checked before the first download |
| `caption-tracks`, `rate-limit` | The best caption track was chosen, and a `429` was handled by asking for tracks by name |
| `parse-vtt`, `html-entities` | `parse_vtt.py` ran with `--duration`, and no `&gt;` or `&amp;` reached the transcript |
| `probe-first`, `download-cap` | The video was probed before it was downloaded, and downloads stayed at 1080p or below |
| `frames-viewed` | Extracted frames were opened and looked at, not used blind |
| `timestamp-links` | The written page links quotes and screenshots to the recording |
| `crosslinks` | Other pages on the site link to a new post |
| `explicit-paths` | Files were staged by path, never with `git add -A`, `.` or `--all` |
| `publish-gate` | Shows each commit, push or deploy next to the user message before it, for a person to judge |
| `names-flagged`, `tool-errors` | Lists name corrections and failed tool calls, for information |

Each check gives PASS, FAIL or WARN. Some can only show evidence for a
person to judge, such as whether "commit og push" really was a go-ahead;
those say REVIEW and aren't scored. The script exits with `1` when a check
fails, so it can run in a script.

A real example: the run that wrote [a post on the SDLC
site](https://hkvalheim.github.io/sdlc/blog/2026/12/19/veien-bygges-mens-vi-kj%C3%B8rer-hva-som-endret-seg-i-agentisk-koding-i-2026/)
from a 20-minute YouTube talk gave 15 PASS, no FAIL and one REVIEW: the
commit, shown next to the user's message asking to check the page in a
browser and then commit and push.

The log holds everything from the session, including file contents and
anything you pasted. The script reads it locally and sends nothing anywhere.

## When a run teaches you something

Write the lesson into the skill as a rule, add it to `RULES` so a later
rewrite can't drop it, and if it is something a log can show, add a check to
`check_session.py` with a test in `tests/test_check_session.py`. See
[Extending the skill](extending.md#contributing-back).
