# Building and publishing a new site

Templates and steps for Phases 3 and 5 in `SKILL.md`: a new MkDocs Material
site in its own repository, deployed to GitHub Pages.

## Contents

- mkdocs.yml
- Deploy workflow
- .gitignore
- File structure
- Create the repository
- Point GitHub Pages at gh-pages
- Check the live site

## mkdocs.yml

Set `language` and the search `lang` to the language of the write-up.

```yaml
site_name: CONFERENCE NAME
site_url: https://USERNAME.github.io/REPO-NAME/
repo_url: https://github.com/USERNAME/REPO-NAME
copyright: >
  Notes by NAME. Quotes belong to the speakers.
  Corrections: <a href="https://github.com/USERNAME/REPO-NAME/issues">open an issue</a>.

theme:
  name: material
  language: en
  features:
    - navigation.tabs
    - navigation.tabs.sticky
    - navigation.top
    - search.highlight
    - content.code.copy

nav:
  - Overview: index.md
  - Talks:
    - "Talk 1": talk1.md

plugins:
  - search:
      lang: en

markdown_extensions:
  - admonition
  - tables
  - attr_list
```

The `copyright` line gives readers and speakers a way to ask for a
correction or removal.

## Deploy workflow

`.github/workflows/deploy.yml`:

```yaml
name: Deploy MkDocs to GitHub Pages
on:
  push:
    branches: [main]
  workflow_dispatch:
permissions:
  contents: write
jobs:
  deploy:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v7
      - uses: actions/setup-python@v7
        with:
          python-version: 3.x
      - run: pip install mkdocs-material
      - run: mkdocs build --strict
      - run: mkdocs gh-deploy --force
```

The workflow builds with `--strict` before deploying, so a broken file link
stops the deploy. Check the action versions against their releases when you
set up a new site.

## .gitignore

macOS file systems are case-insensitive by default, so a pattern like
`Keynote/` also matches `docs/images/keynote/` and silently keeps those images
out of git. Anchor folder patterns to the repository root with a leading `/`:

```
.DS_Store
**/*.HEIC
**/*.heic
/Keynote/
/TalkFolder1/
/media/
site/
```

`/media/` holds downloaded video and intermediate caption files. Keep them
out of the repository.

## File structure

```
docs/
  index.md          # overview, talk list, themes, glossary
  talk1.md
  images/
    talk1/          # lowercase, no spaces
      what-the-slide-shows.jpg
/TalkFolder1/       # photo originals, ignored
/media/             # downloaded video and captions, ignored
  talk1/
    source.mp4
    source.vtt
mkdocs.yml
.github/workflows/deploy.yml
.gitignore
README.md           # link to the live site, and how to run it locally
```

## Create the repository

```bash
git init && git add . && git commit -m "Add conference notes site"
gh repo create REPO-NAME --public --source=. --push
```

Ask the user before choosing `--public`. It publishes notes, quotes and
images the moment you push, so check the reuse terms first. `--private`
keeps it unpublished, but GitHub Pages on a private repository needs a paid
plan.

## Point GitHub Pages at gh-pages

`mkdocs gh-deploy` pushes the built site to the `gh-pages` branch. If Pages
is set to publish from `main` instead, GitHub serves the repository's
`README.md` rather than the site. Set the source explicitly after the first
deploy has created `gh-pages`:

```bash
gh api --method PUT repos/OWNER/REPO/pages \
  --field build_type=legacy \
  --field 'source[branch]=gh-pages' \
  --field 'source[path]=/'

gh api repos/OWNER/REPO/pages --jq '.build_type, .source.branch'
# legacy
# gh-pages
```

If Pages isn't enabled yet, the same body works with `--method POST`. Then
run the workflow again (`gh workflow run deploy.yml`).

## Check the live site

Wait for the workflow (`gh run watch --exit-status`). The Pages CDN can
answer 404 for a new page for 30-60 seconds after that, so retry before
treating it as a broken deploy:

```bash
for i in 1 2 3 4 5 6; do
  code=$(curl -s -o /dev/null -w '%{http_code}' "https://USERNAME.github.io/REPO-NAME/NEW-PAGE/")
  [ "$code" = 200 ] && break; sleep 15
done; echo "$code"
```

Then open the site in a browser (Playwright or any browser tool) and check
that the Material theme renders rather than the README, that the title comes
from `docs/index.md`, and that images load on the talk pages.
