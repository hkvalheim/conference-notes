# Adding talks to an existing site

Most runs don't build a new site. They add one talk to a site that is
already live, or go back to an older post. This file covers both.

## Contents

- Write into the site that exists
- Cross-link into the site
- Generated pages and lists
- Dates
- Order, series and the build
- Publishing to a live site
- Retrofitting screenshots onto older posts
- Retrofitting timestamp links onto published images

## Write into the site that exists

Skip the scaffolding (Phases 3 and 5 in `SKILL.md`). Before writing, read two
or three of the site's recent posts and match them: front matter, heading
structure, image folder and path depth, how sources are cited, and how
posts end. A site with a blog plugin often builds the URL from the title,
not the file name, so find the real path in the built site instead of
guessing it. With Material's blog plugin, put `<!-- more -->` after the
introduction: it sets where the excerpt on the blog index ends.

Before fetching anything, check whether the talk was already handled in
another repository on the same machine. Reuse its transcript and frames,
and copy any images into this site; never link to images in another
repository.

If the site keeps conventions that the general skill can't know, such as
the exact closing headings, the language, which folders hold reference
pages or the format of its data files, write them into a project-local copy
of the skill. See "Extending the skill" in the docs.

## Cross-link into the site

A new post that nothing links to is a dead end. On a site with reference
pages (architecture, practices, a glossary), find 2-5 of them that the talk
genuinely confirms, extends or complicates. For each:

1. Add a short paragraph, two to four sentences, saying what the talk adds
   or confirms, with a link to the new post.
2. List the edit: in the post (a "what we changed" section, if the site
   uses one) or at least in the commit message.

Don't force a link where the connection is thin: a weak link is worse than
none. Compute every anchor you link to, as in `SKILL.md`.

## Generated pages and lists

Some tables, counts and lists on a site are built from data, not written by
hand. Before editing one, look for what generates it: `hooks/` or `macros`
in `mkdocs.yml`, a `data/` folder, placeholders such as `{{...}}` in the
page. If it is generated, change the data file, and never write a count by
hand: it goes stale with the next post.

A new page outside the blog must appear in every list that names pages:
`nav`, plugin lists such as the `llmstxt` plugin's `sections`, and any
index page. Check the built output (for example `site/llms.txt`) to see it
there.

## Dates

- Give every post an explicit date in one consistent format, either in front
  matter or as a `**Published:**` / `**Talk date:**` line.
- The upload date is not always the talk date. Read both from the metadata,
  and check the title slide, which often shows the session date:

  ```bash
  yt-dlp --skip-download \
    --print "%(upload_date)s|%(duration)s|%(channel)s|%(title)s" "VIDEO_URL"
  ```

- A post about a talk gets the talk's date. An analysis written today from
  older material gets today's date, with the source's own date in the
  introduction.

## Order, series and the build

- Insert a new post at its place by date in the nav and in any index page,
  not at the end. If it's unclear which date to sort by, ask once, then use
  the same rule for every post.
- A talk split over several videos gets one shared slug with a `-part-N`
  suffix, and every part links to the others.
- Run `mkdocs build --strict` after any reorder, not only after new content.

## Retrofitting screenshots onto older posts

Posts written from a transcript alone can get screenshots later. This is an
edit to published pages, so keep the prose and add images to it.

1. **Find each post's real source.** A post can cite several videos: the
   talk itself, a teaser, a related talk mentioned in passing. The first
   video link in the file is not always the source. Check the post's own
   source section.

   ```bash
   grep -oE 'https://(www\.)?(youtube\.com|youtu\.be|vimeo\.com)/[^)"[:space:]]+' docs/**/*.md
   ```

2. **Probe each one** as described in `SKILL.md`. Skip talking-head and
   PDF-only sources, and say which ones you skipped and why, so nobody
   investigates the same dead end again.
3. **Find the moments from the existing prose.** Grep the transcript for the
   quotes and claims the post already makes.
4. Extract, review, convert and insert the images next to the paragraphs
   that discuss them.

## Retrofitting timestamp links onto published images

To add a `▶` link under an image that is already published, find the frame
that matches it. Don't take the transcript time of the nearby quote. Download
the source, extract candidate frames around the likely moment, and compare
them with the published image side by side (scale both to the same height
first, or `hstack` fails with "Input 1 height ... does not match"). The right
frame can sit in a window of about three seconds.

## Publishing to a live site

Find out how the site is deployed before publishing: read
`.github/workflows/`. If a workflow deploys on push, push and then confirm
the run, and don't run `mkdocs gh-deploy` by hand:

```bash
git push origin main
gh run list --limit 1   # completed success
```

Before you commit:

- **Look at the repo first.** `git status --short` should show only what you
  changed. Anything else may be another session's or the user's work in
  progress: stop and ask.
- **Stage explicit paths:** the post, its image folder and the pages you
  cross-linked. Never `git add -A`, which sweeps in editor state and other
  people's changes.
- **Ask before each commit and push,** unless the user has already said to
  go ahead for this batch.
- **Check it in a browser locally** (`mkdocs serve`) before pushing: images,
  the excerpt cut and the cross-links, not only the build.
