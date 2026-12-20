# Extending the skill

The general skill can build a new site or add a talk to an existing one,
including cross-links into the site's pages, editing generated tables at
their data file, and publishing through the site's own pipeline. If your
site has conventions the general skill can't know, such as the exact
closing headings, the language, which folders hold reference pages or the
format of its data files, write them into a project-local copy of the skill
so the agent follows them every time.

## How to fork it

Keep the general skill unchanged in an `upstream/` folder, and write only
your site's rules in the fork's own `SKILL.md`. Then a new version is a copy
you can diff, not a merge into text you have edited.

1. **Pick the folder.** `.claude/skills/conference-notes/` is read by Claude
   Code and GitHub Copilot; `.github/skills/` or `.agents/skills/` by GitHub
   Copilot. Claude Code loads skills in the project's `.claude/skills/` at
   startup, and skills in a subfolder's `.claude/skills/` the first time the
   agent reads or edits a file in that subfolder.
2. **Copy a tagged release into `upstream/`,** with the general `SKILL.md`
   renamed so the agent doesn't find two skills with the same name:

   ```bash
   F=.claude/skills/conference-notes; T=$(mktemp -d)
   gh skill install hkvalheim/conference-notes conference-notes@v1.2.1 --dir "$T"
   mkdir -p $F/upstream
   cp "$T/conference-notes/SKILL.md" $F/upstream/conference-notes.md
   cp -R "$T/conference-notes/references" "$T/conference-notes/scripts" $F/upstream/
   chmod +x $F/upstream/scripts/*
   ```

   The front matter of `upstream/conference-notes.md` keeps the version
   (`github-ref`). The scripts come along, so the fork works on a machine
   without the general skill. Never edit anything in `upstream/`.
3. **Write the fork's `SKILL.md`.** Give it the same `name`, and a
   `description` that says what your fork does: the agent decides when to
   use a skill from that text. Then:
   - tell the agent to read `upstream/conference-notes.md` first, and
     `upstream/references/existing-site.md` if it writes into a site that
     exists;
   - say where the scripts are (`upstream/scripts/`);
   - say that this file wins where the two disagree.
4. **Add only what the general skill can't know:** where the page goes, its
   front matter and closing sections, the language, which pages it links
   into, the format of the site's data files, and how the site is built and
   deployed. Leave out what `upstream/` already covers. Since 1.2.0 that
   includes cross-linking, editing generated tables at their data file,
   retrofitting older posts, and the publishing rules.

See [the project-local fork use case](use-cases/project-fork.md) for a real
example: the SDLC site's fork is about 200 lines on top of `upstream/`.

## Keeping a fork in sync

Changes in this repository don't reach a fork by themselves. When a new
version is released (see the
[changelog](https://github.com/hkvalheim/conference-notes/blob/main/CHANGELOG.md)),
repeat step 2 with the new tag after removing the old `upstream/references`
and `upstream/scripts`, and read `git diff`. Then look through your own
`SKILL.md` for rules the new version made general, and delete them there.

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
