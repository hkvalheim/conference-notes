# Extending the skill

The general skill can build a new site or add a talk to an existing one,
including cross-links into the site's pages, editing generated tables at
their data file, and publishing through the site's own pipeline. If your
site has conventions the general skill can't know, such as the exact
closing headings, the language, which folders hold reference pages or the
format of its data files, write them into a project-local copy of the skill
so the agent follows them every time.

## How to fork it

1. Copy `skills/conference-notes/` into your repository:
   - `.claude/skills/conference-notes/` is read by Claude Code and GitHub
     Copilot.
   - `.github/skills/` or `.agents/skills/` is read by GitHub Copilot.

   Claude Code loads skills in the project's `.claude/skills/` at startup.
   Skills in a subfolder's `.claude/skills/` load the first time the agent
   reads or edits a file in that subfolder.
2. Keep the `scripts/` folder in your copy, so the fork works on a machine
   without the general skill.
3. Keep the transcript and screenshot steps (Phases 0 and 0.5) and the
   `references/` files for Vimeo and local transcription as they are. They
   don't depend on where the output goes.
4. Replace what happens after the transcript with your site's rules: where
   the page goes, its front matter, which pages it links into, and how it is
   built and deployed.
5. Rewrite the `description` in the front matter so it says what your fork
   does. The agent decides when to use a skill from that text.
6. If the site has older posts without screenshots, keep the retrofitting
   section from `references/existing-site.md`.
7. Leave out what the general skill already does. Since 1.2.0 that includes
   cross-linking, editing generated tables at their data file, and the
   publishing rules. A fork that repeats them has two copies to keep in sync.

See [the project-local fork use case](use-cases/project-fork.md) for a real
example.

## Keeping a fork in sync

A fork is a copy, so changes in this repository don't reach it by
themselves. Check the [changelog](https://github.com/hkvalheim/conference-notes/blob/main/CHANGELOG.md)
now and then, and copy in changes to the transcript and screenshot steps and
the scripts, even when your own publishing steps haven't changed.

## Checking runs of a fork

`evals/check_session.py` checks any run, fork or not. For conventions only
your site has, such as fixed closing headings or a required co-author, add a
profile next to the existing `--profile sdlc`, which checks the SDLC site's
author list, closing sections and cross-links. See
[Testing the skill](testing.md#level-3-checking-a-real-run).

## Contributing back

If a run teaches you something that would help any site, such as a new
caption problem, an `ffmpeg` error or a better check, open an issue or a pull
request. Write it as a rule with one sentence on why, add it to the `RULES`
list in `tests/test_skill_invariants.py` so a later rewrite can't drop it,
and run `python3 -m pytest tests`. A fix to `parse_vtt.py` gets a golden
fixture in `tests/fixtures/golden/` with the caption format that broke it.
