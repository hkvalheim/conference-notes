# conference-notes

**conference-notes** is an agent skill for Claude Code, GitHub Copilot and
other assistants that read `SKILL.md` files. It turns a talk recording and
whatever else you have from it (notes, an AI draft, photos) into a written-up
page where every quote and screenshot links back to the second it comes from.

It can build and publish a new [MkDocs
Material](https://squidfunk.github.io/mkdocs-material/) site for a whole
conference, or add one talk to a site you already have.

![A talk page made with the skill: a slide screenshot with a link to the same moment in the recording](assets/example-output.png){ width="720" }

*A talk page from [javazone-2026](https://hkvalheim.github.io/javazone-2026/). The "▶ Se dette i opptaket" link under the slide opens the recording at that second.*

## What you give it

- A link to the recording: YouTube, Vimeo, X, or another site that
  [yt-dlp](https://github.com/yt-dlp/yt-dlp) supports
- Optionally: your notes, an AI-generated draft, photos from the room, the
  conference program

## What you get

- One page per talk, with the transcript's details and numbers worked into
  your notes, and short verbatim quotes attributed to the speaker
- Screenshots taken at the moments the text quotes or describes, each with a
  `▶` link to that second in the recording
- For a new conference: an overview page with the themes that cut across the
  talks, built and deployed to GitHub Pages

## What it does differently from "summarize this video"

- **Screenshots are evidence, not decoration.** The skill first checks that a
  talk has slides or a screen share at all, then takes frames from the
  moments a quote describes. A talking-head recording gets no images rather
  than a portrait.
- **It checks what captions get wrong.** It picks the most complete caption
  track, measures words per minute to catch missing text, checks names
  against the slides, and confirms who is speaking in a panel by reading the
  name tag on screen.
- **It checks links and claims before publishing.** Every link is fetched,
  and a status such as "open" or "fixed" is checked against the current state.
- **It respects the site it writes into.** In an existing site it links
  the new page from two to five pages it genuinely relates to, edits
  generated tables at their data file, and publishes through the site's own
  pipeline: it checks `git status` first, stages files by path, and asks
  before each commit and push.
- **It is tested, and so are its runs.** Tests in CI fail if a rewrite drops
  a rule learned from a real run, and a script checks a finished run from the
  agent's session log. See [Testing the skill](testing.md).
- **It handles the hard sources.** Vimeo (no captions, a bot check in front
  of the player) and Norwegian speech have tested fallbacks instead of
  trial and error.

## In use

- [**javazone-2026**](https://hkvalheim.github.io/javazone-2026/): a
  standalone site with eight JavaZone 2026 talks, all from Vimeo and
  transcribed locally. See the [standalone use case](use-cases/standalone-site.md).
- [**SDLC**](https://hkvalheim.github.io/sdlc/): a Norwegian knowledge base
  that uses a project-local copy of the skill to add talks to its blog, with
  more than 80 posts so far. See the [project-local fork use case](use-cases/project-fork.md).

## Where to go next

- [**Installation**](installation.md): get the skill into your agent
- [**How it works**](how-it-works.md): the steps, and the tools behind each one
- [**Platforms and limitations**](limitations.md): what it has been tested on
- [**Security considerations**](security.md): what to know before running it
- [**Testing the skill**](testing.md): the tests, and how to check a real run
- [**Extending the skill**](extending.md): adapting it to your own site

Source, issues and changelog:
[github.com/hkvalheim/conference-notes](https://github.com/hkvalheim/conference-notes)
