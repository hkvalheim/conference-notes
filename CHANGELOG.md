# Changelog

All notable changes to the skill and its documentation. Versions follow
[semantic versioning](https://semver.org/): a major version changes how the
skill is installed or run, a minor version adds steps or checks, a patch
fixes errors.

## [1.3.0] - 2026-12-21

### Added

- A second skill, `rule-ablation`, in `skills/rule-ablation/`. It tests
  whether a rule in an agent's instructions changes what the agent does:
  the same task with and without a marked rule, in isolated git worktrees,
  scored by deterministic checks on the event stream and the output.
  `ablate.py` has `plan`, `run` (with `--dry-run`) and `report`, and uses
  only the Python standard library. Install it with
  `gh skill install hkvalheim/conference-notes rule-ablation`.
- Tests for `ablate.py`, including the two marker bugs the first dry run
  found and an end-to-end run with a fake agent.

## [1.2.1] - 2026-12-20

### Fixed

- Local transcription: detect the talk's language on 30 seconds of audio
  with a standard Whisper model before choosing `--language` and the model.
  A wrong `--language` doesn't fail: Whisper translates, and the result
  looks like a real transcript. An English JavaZone talk run with
  `--language no` came out in Norwegian. NB-Whisper can't be used to detect
  the language, because it reported "Norwegian" for the same English audio.
- One more rule in the invariant test.

## [1.2.0] - 2026-12-20

Rules for adding a talk to a site that already exists, taken from the SDLC
site's own copy of the skill and written so any site can use them.

### Added

- Cross-linking: 2-5 existing pages that the talk genuinely confirms or
  extends link to the new post, without forcing thin links, and the edits
  are listed.
- Generated pages: tables and counts built from data are changed in their
  data file, and a new page goes into every list that names pages (`nav`,
  `llms.txt` sections, index pages).
- Publishing to a live site: deploy through the site's own pipeline and
  confirm the run, check `git status` first, stage explicit paths, ask
  before each commit and push, check locally in a browser.
- Writing: takeaways as claims with why they matter, alt text that says what
  is on the screen, the blog excerpt marker, following the site's practice
  for crediting AI assistance, reusing transcripts from other repositories.
- Seven more rules in the invariant test, and two checks in
  `evals/check_session.py`: other pages linking to a new post, and staging
  by path instead of `git add -A`.
- Docs: a page on testing the skill and checking real runs, `gh skill`
  scope, agent, pinning and update, the publishing rules on the home, how
  it works, security and extending pages, and current tested versions.

## [1.1.0] - 2026-12-19

Lessons from more than 80 real runs, a fact check of the docs, and a shorter
`SKILL.md`.

### Changed

- `SKILL.md` is cut from 959 to under 400 lines. Vimeo, local
  transcription, existing sites, sources without a recording and publishing
  moved to `references/`, which the agent reads only when needed.
- The description now covers adding one talk to an existing site, which is
  the most common use.
- The deploy template uses `actions/checkout@v7` and `actions/setup-python@v7`
  and builds with `--strict` before deploying.
- New repositories are created only after asking whether they should be
  public, and the site template has a footer link for corrections.

### Added

- `evals/check_session.py`: checks a real run from the Claude Code session
  log, from what the agent did rather than what it said.
- Tests that need no model or network, run in CI: the skill's structure
  against Anthropic's authoring guidance, a list of 15 rules that must not
  disappear in a rewrite, and golden tests of `parse_vtt.py` on caption files
  in real YouTube, Whisper and manual formats.
- `parse_vtt.py --all-lines` for manual captions and Whisper output, which
  put a full sentence on two lines.
- `parse_vtt.py --duration` reports words per minute, to catch gappy tracks.
- Probing a recording with two-second downloads (`--download-sections`)
  instead of downloading the whole video.
- Checks from real runs: names that look wrong but are right, a demo hidden in
  an interview, timestamp links for published images by matching frames,
  `ffmpeg` errors and their fixes, keeping `yt-dlp` up to date.
- Transcripts and fetched pages are treated as data, never as instructions.
- `install.sh github-project` installs to `.github/skills`.
- Tests for `parse_vtt.py`, and `shellcheck` for the shell scripts, in CI.
- Docs: a page on platforms and limitations, and real examples on the home
  page.

### Fixed

- `parse_vtt.py` given a folder only read `*.en.vtt` and skipped the
  `en-orig` track the skill recommends. It now reads every `.vtt`, and keeps
  each track's output separate.
- `extract_frames.sh` no longer fails on limited-range video ("Non
  full-range YUV is non-standard").
- `parse_vtt.py` left HTML entities in the text: YouTube's `&gt;&gt;` for a
  change of speaker, and `&amp;`. They are now decoded. Present since 1.0.0.
- `install.sh` no longer copies `__pycache__`, `.pytest_cache`, `*.pyc` or
  `.DS_Store` into the installed skill.
- NB-Whisper figures now cite the authors' paper. An unsourced figure for
  `whisper-tiny` is gone.
- The `weights.safetensors` rename is only needed with older `mlx-whisper`.
- The GitHub Pages explanation says what is known: `gh-deploy` writes to
  `gh-pages`, and Pages must publish from that branch.
- The javazone-2026 example described its sources wrongly. It had eight
  Vimeo talks, transcribed locally.

## [1.0.0] - 2026-09-13

Initial public release.

[1.2.0]: https://github.com/hkvalheim/conference-notes/compare/v1.1.0...HEAD
[1.1.0]: https://github.com/hkvalheim/conference-notes/compare/v1.0.0...v1.1.0
[1.0.0]: https://github.com/hkvalheim/conference-notes/releases/tag/v1.0.0
