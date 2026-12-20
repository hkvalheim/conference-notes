---
name: rule-ablation
description: Sets up and runs rule ablation for a repository's agent instructions (AGENTS.md, CLAUDE.md, copilot-instructions.md, .instructions.md files, skills, agent and orchestrator prompts) to find out which rules actually change what the agent does. Runs the same fixed task with and without a rule in isolated git worktrees, scores each run with deterministic checks on the agent's event stream and output, and recommends keep, remove or move-to-enforcement per rule. Use when asked to ablate, prune, audit or slim agent rules or instruction files, to test whether a rule or skill works, to check rules after a model change, or to set up rule evals from scratch.
license: MIT
---

# Rule ablation

A rule in an instruction file is a claim: "with this text, the agent does X".
Ablation tests the claim. Run the same task with the rule and without it,
score both with the same deterministic checks, compare. A rule whose removal
changes nothing is using context without doing work.

Ordinary evals ask "does this new rule help?". Ablation asks the reverse:
"do the rules we already have still earn their place?". Without it,
instruction files only grow.

## Ground rules

- **Never touch the main working tree.** The repo may have other sessions
  running. Every run happens in its own detached worktree outside the repo,
  under `runs_dir`, and is removed after scoring. Don't commit, push, open
  PRs or deploy from a run: deny those tools in the agent command.
- **Pin the model.** Record model, CLI version and base commit for every run.
  A tool set to "auto" may pick a different model per task, which swamps any
  effect of a rule. Results are only comparable within one model.
- **Checks are deterministic.** A script decides PASS/FAIL from the event
  stream and the files. No LLM judge in the first version.
- **Don't tell the agent it's being tested.** Neutral run names, no markers
  in what it reads, the checker outside the worktree.
- **Small numbers, honest verdicts.** Three runs per variant is the floor.
  Only call a difference real when it is large (3/3 vs 0/3, 5/5 vs 1/5).
- **Ask before spending.** Each run is a full agent session. State the run
  count and per-run budget cap, and get the user's go-ahead before the first
  batch.

## Steps

### 1. Inventory the rules

Find every place the agent gets instructions from, in this repo and outside
it: root and nested `AGENTS.md`/`CLAUDE.md`, `.github/copilot-instructions.md`,
`.github/instructions/*.instructions.md`, skills, custom agents and
subagent prompts, hooks, orchestrator or stage prompts, and user-level files
(`~/.claude/CLAUDE.md`, user skills, `~/.copilot/`). User-level instructions
can't be ablated from the repo: list them, and keep them identical across
variants.

For each rule, write down in `ablation.toml` (template in `templates/`):

- `id`: short kebab-case name
- `claim`: what the rule should make the agent do or not do, as observable
  behaviour
- `origin`: the incident or review comment that created it, if known
- `checks`: what in the event stream or output would show the claim

A rule you can't write a claim and check for is not testable. That is a
finding: rewrite it so it is, or ask whether it is needed at all.

Also note **where in a long orchestration the rule acts**: which stage, and
whether that stage's agent even loads the file. Subagents and later stages
often don't see the root instructions. A rule in the wrong place shows no
effect for that reason.

### 2. Make the rules addressable

Wrap each rule in markers, in every file where it appears:

```markdown
<!-- rule:run-tests-first -->
Run the tests before you edit any code.
<!-- /rule:run-tests-first -->
```

`scripts/ablate.py` strips all markers before the agent sees the files, and
deletes the marked text of the rule being ablated. Set `A` to the script
where this skill is installed (`.claude/skills/`, `.github/skills/` or
`.agents/skills/`), then run:

```bash
A=.agents/skills/rule-ablation/scripts/ablate.py
python3 $A plan
```

It lists each rule, where it is marked, its checks, and flags rules that are
`NOT MARKED`, have `NO CHECK`, or are `DUPLICATED`. A duplicated rule must be
removed everywhere at once, or the ablation shows no effect because the copy
still works. Duplicates are also a finding on their own. Copies in files
another agent reads (for example `.github/copilot-instructions.md` when you
test Claude Code) show up as duplicates too, but only the copies the agent
under test reads affect the result. Copies that differ between agents' files
are drift, and also a finding.

Mark the rule *and* the sentences around it that say the same thing. Text
left next to a removed rule can carry the instruction on its own.

### 3. Choose the benchmark tasks

One to three tasks, each:

- **Fixed:** same base commit, same inputs. External inputs (pages, APIs,
  recordings) cached as fixtures, so the world doesn't change between runs.
- **Small:** minutes, not hours. It must stop by itself: say where in the
  prompt ("Stop when the tests pass. Do not commit.").
- **Exercising the rules under test.** A rule about the review stage needs a
  task that reaches review.

For a **long orchestration**, don't replay the whole pipeline. Snapshot the
state at the entry of one stage (commit, handoff files, plan) as a fixture,
and make the task "resume this stage from the snapshot". `setup` in the task
restores the snapshot inside the worktree.

### 4. Write the checks

Kinds in `ablate.py`:

| Kind | PASS when | Typical use |
|---|---|---|
| `tool_regex` | a tool call matches (or, with `expect = "absent"`, none does) | "never runs `git push --force`" |
| `order` | first `before` call precedes first `after` call; NA if `after` never happens | "runs tests before editing" |
| `file_regex` | a file in the worktree matches (or doesn't) | "no skipped tests", "findings have file:line" |
| `command` | a shell command in the worktree exits 0 | "the tests pass" |

Separate **process checks** (how the agent got there: "used `slugify`") from
**outcome checks** (whether the result is right: "the anchor resolves"), and
decide on outcome. A rule can change the route without changing the result.
Give every task at least one outcome check. Use `tasks = [...]` on a check
that only applies to some tasks, so it reports NA elsewhere.

Prove each check before trusting it: it must FAIL on a run where the agent
did the wrong thing. A check that has never failed proves nothing. A quick way
is to run the `floor` variant once.

### 5. Run

Get the go-ahead first, stating runs × budget. Then:

```bash
python3 $A run --task fix-failing-test --variant baseline
python3 $A run --task fix-failing-test --variant without:run-tests-first
python3 $A run --task fix-failing-test --variant floor        # optional: no marked rules at all
```

`without:a,b` removes a group. With many rules, ablate groups first and
split only the groups that show an effect.

Each run leaves `runs_dir/<id>/` with `events.jsonl`, `stderr.txt`,
`diff.patch`, the task's artifacts and `meta.json` (variant, model, base,
check results). A lock file stops two runners colliding.

### 6. Decide

```bash
python3 $A report
```

| Result | Do |
|---|---|
| Works (clear drop without it) | Keep it. Keep its check as a regression test. Ask whether it could move up to a hook, lint rule, test or API, where it can't be skipped. |
| No measurable effect | Remove it, or move the judgment somewhere enforceable. Re-run the outcome check to confirm nothing else broke. |
| Harms (better without it) | Remove it. |
| Unclear | More runs, or a sharper task or check. Don't decide on noise. |
| Changes the process, not the outcome | The agent reaches the same result another way, usually by copying examples in the codebase. The rule is cheap insurance at best. |
| Outcome unreliable even with the rule (baseline below 100 %) | Prose isn't enough. Move the rule up: a hook, lint rule, test or build check that fails the wrong result. |

The codebase competes with every rule. Agents read existing files and copy
what they find, so an ablation measures "the rule, given this codebase". That
is the right question, but it means a rule can look redundant because the
code already teaches it, and stop looking redundant when the code changes.

Write each decision to `ablation/LEDGER.md`: date, rule, model, counts,
decision, PR. Re-run the ledger's rules when the model or the CLI changes: a
rule a weaker model needed may be dead weight for the next one, and the
reverse.

## Agent support

`ablate.py` parses Claude Code's `--output-format stream-json` (tested) and
Copilot CLI's `--output-format json` (the event envelope was read from
Copilot CLI 1.0.114, but the tool-call keys are untested). Look at one real
Copilot stream and adjust `events_copilot()` before relying on it. Another
agent needs only a parser that yields `(tool_name, json_input)` pairs.

`examples/sdlc-ablation.toml` is a complete, real setup: two rules from the
SDLC site's `CLAUDE.md`, two tasks, process and outcome checks. Its results
are on https://hkvalheim.github.io/sdlc/best-practices/regelablasjon/.
