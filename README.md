# conference-notes

[![CI](https://github.com/hkvalheim/conference-notes/actions/workflows/ci.yml/badge.svg)](https://github.com/hkvalheim/conference-notes/actions/workflows/ci.yml)
[![Docs](https://github.com/hkvalheim/conference-notes/actions/workflows/deploy.yml/badge.svg)](https://hkvalheim.github.io/conference-notes/)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

An agent skill for Claude Code, GitHub Copilot and other assistants that read
`SKILL.md`. It turns a talk recording (YouTube, Vimeo, X or another
[yt-dlp](https://github.com/yt-dlp/yt-dlp) source), plus any notes, AI draft
or photos you have, into a written-up page where every quote and screenshot
links to the second it comes from. It can build a new
[MkDocs Material](https://squidfunk.github.io/mkdocs-material/) site on
GitHub Pages, or add the talk to a site you already have.

📖 **Docs:** https://hkvalheim.github.io/conference-notes/

![A talk page made with the skill: a slide screenshot with a link to the same moment in the recording](assets/example-output.png)
*From [javazone-2026](https://hkvalheim.github.io/javazone-2026/), a site built with this skill. The "▶ Se dette i opptaket" link under the screenshot opens the recording at that second.*

## What it does

- Fetches captions, picks the most complete track and checks it for missing
  text and misspelled names, or transcribes locally when there are no usable
  captions.
- Confirms who is speaking in panels by reading the name tag on screen.
- Takes screenshots at the moments the text quotes, after checking that the
  talk has slides at all.
- Links every quote and screenshot to its moment, and fetches every link
  before publishing.
- Builds and deploys a new site, or writes into an existing one.

In use: [javazone-2026](https://hkvalheim.github.io/javazone-2026/) (8 talks)
and the [SDLC knowledge base](https://hkvalheim.github.io/sdlc/) (80+ posts,
through a project-local fork).

## Install

```bash
# GitHub CLI 2.90+ (gh skill is in public preview)
gh skill install hkvalheim/conference-notes conference-notes
gh skill install hkvalheim/conference-notes rule-ablation   # optional, see below

# Node.js 22.20+
npx skills add hkvalheim/conference-notes

# Clone and copy
git clone https://github.com/hkvalheim/conference-notes.git
cd conference-notes
./install.sh claude-code    # or: claude-code-project, copilot, copilot-agents, copilot-project, github-project, custom <dest>
```

The skill needs `yt-dlp`, `ffmpeg` and `mkdocs-material`, plus `gh` for new
sites. It is built and tested on macOS with Apple Silicon. See
[Installation](https://hkvalheim.github.io/conference-notes/installation/) and
[Platforms and limitations](https://hkvalheim.github.io/conference-notes/limitations/).

## Rule ablation

`skills/rule-ablation/` is a separate skill, built while testing this one.
It answers a question invariant tests can't: does a rule in `AGENTS.md`,
`CLAUDE.md`, `copilot-instructions.md` or a skill actually change what the
agent does? It runs the same small task with and without a marked rule, each
run in its own git worktree outside the repo, and scores the agent's event
stream and output with deterministic checks. It works with Claude Code
(tested) and Copilot CLI (event parser not yet tested on real tool calls).
The first real run, with results, is written up at
[Regelablasjon](https://hkvalheim.github.io/sdlc/best-practices/regelablasjon/)
(Norwegian).

## Repository layout

```
skills/conference-notes/   # the skill: SKILL.md, references/, scripts/
skills/rule-ablation/      # a second skill: tests whether agent rules change what the agent does
tests/                     # tests for the helper scripts
docs/                      # this documentation site
mkdocs.yml
install.sh
CHANGELOG.md
```

## Development

```bash
python3 -m pytest tests          # scripts, golden caption files, the skill's rules
mkdocs build --strict            # docs
```

The tests run without a model or network, in CI on every pull request:

- `tests/test_skill_invariants.py` checks `SKILL.md` against Anthropic's
  authoring guidance (under 500 lines, a description of at most 1,024
  characters, every reference linked one level deep) and keeps a list of
  rules that must not disappear in a rewrite. Reword a rule on purpose, and
  you update its entry in the same change.
- `tests/test_golden.py` runs `parse_vtt.py` on caption files in real
  YouTube, Whisper and manual formats and compares with a stored expected
  output. See [tests/fixtures/golden/README.md](tests/fixtures/golden/README.md).

### Checking a real run

`evals/check_session.py` reads a Claude Code session log
(`~/.claude/projects/<project>/<id>.jsonl`) and checks what a
`/conference-notes` run actually did. It looks at the tool calls, not at what
the agent said. The checks cover:

- which skill files were read, including the repo's own copy;
- whether the video was probed with `--download-sections` before a full
  download;
- whether `parse_vtt.py` ran with `--duration`;
- whether HTML entities leaked into the transcript;
- whether frames were looked at, and whether timestamp links were written;
- whether other pages link to a new post, and whether files were staged by
  path rather than with `git add -A`.

Every commit, push and publish is listed next to the user message before it,
for a person to judge.

```bash
python3 evals/check_session.py --latest            # newest session for this folder
python3 evals/check_session.py LOG.jsonl --list    # the runs in a log
python3 evals/check_session.py LOG.jsonl --run 3 --json
```

`--profile sdlc` adds one site's post conventions, as an example of
site-specific checks.

## License

MIT. See [LICENSE](LICENSE).
