# Use case: a project-local fork

Not every write-up needs a new site. The
[**SDLC knowledge base**](https://hkvalheim.github.io/sdlc/) is a Norwegian
site about agentic software development with a blog of more than 80 posts,
many of them built from talks with this skill. Scaffolding a second site
there would make no sense, so the repository keeps its own adapted copy at
`.claude/skills/conference-notes/`.

## How the fork is laid out

Since 1.2.0 the fork keeps the general skill unchanged next to its own
rules, instead of an edited copy of it:

```text
.claude/skills/conference-notes/
├── SKILL.md                     # only what is specific to this site
└── upstream/                    # the general skill, copied unchanged
    ├── conference-notes.md      # the general SKILL.md, renamed
    ├── references/
    │   ├── existing-site.md
    │   ├── local-transcription.md
    │   ├── publishing.md
    │   ├── sources-without-recording.md
    │   └── vimeo.md
    └── scripts/
        ├── extract_frames.sh
        └── parse_vtt.py
```

- **`SKILL.md`** is the only skill the agent loads. It tells the agent to
  read `upstream/conference-notes.md` and `upstream/references/existing-site.md`
  first, then adds the site's own rules. Where the two disagree, `SKILL.md`
  wins.
- **`upstream/conference-notes.md`** is the general `SKILL.md` under another
  name, so the agent doesn't find two skills called `conference-notes`. Its
  front matter still says which version it is (`github-ref`, for example
  `refs/tags/v1.2.1`). Its links to `references/` work unchanged, because
  the folder layout inside `upstream/` is the same as in this repository.
- **The scripts** are in `upstream/scripts/`, so the fork works on a machine
  that has never installed the general skill.

## What the fork's own `SKILL.md` holds

About 200 lines, down from almost 500 before 1.2.0:

- The post template: front matter with the site's authors and categories,
  Norwegian prose with English quotes, and the same four closing sections on
  every post.
- Images at 1600 px and quality 80, because the frames are dense slides.
- Which pages to cross-link into: architecture, best practices and the
  glossary.
- The site's data files: the reading list in `data/pensum.yml` with its
  coverage per domain, and the feature matrix.
- How the site is checked and published: which venv builds it, the
  site's own browser driver, other sessions on the same repository, which
  files never to stage, and deploying through GitHub Actions.
- The checker profile, `check_session.py --profile sdlc`.

Everything else comes from `upstream/`: transcripts, caption checks,
probing, frames, timestamp links, anchors, Vimeo, local transcription,
cross-linking, generated pages and publishing to a live site.

## Keeping it in sync

Because `upstream/` is never edited, a new version is a copy, not a merge:

```bash
gh skill update --all
U=~/.claude/skills/conference-notes; D=.claude/skills/conference-notes/upstream
cp $U/SKILL.md $D/conference-notes.md
rm -rf $D/references $D/scripts && cp -R $U/references $U/scripts $D/
find $D -name __pycache__ -prune -exec rm -rf {} +; chmod +x $D/scripts/*
```

`git diff` then shows exactly what the new version changed. Syncing 1.2.1,
which added a language check before local transcription, changed one
reference file and the version line in `upstream/`, and only the version
number in the site's own `SKILL.md`.
After a sync, look through `SKILL.md` for rules the new version made
general, and delete them there.

## What it taught the general skill

Running the skill on dozens of talks in one site surfaced most of the checks
now in the general version: choosing the `en-orig` caption track, reading
speakers' name tags in panels, computing anchors for Norwegian headings,
cheap probing with two-second downloads, and pixel-matching when adding
timestamp links to published images. In 1.2.0 its rules for cross-linking,
generated pages and publishing to a live site moved into the general skill,
which is what made the fork small enough to split this way. A Vimeo test of
the synced copy found the missing language check that became 1.2.1.

See [Extending the skill](../extending.md) to set up a fork in your own
repository.
