# How it works

The skill is a set of instructions for an AI coding agent, not a program. It
tells the agent which command-line tools to run, in what order, and what to
check along the way. The agent's own model does the reading and writing.

## The steps

```mermaid
flowchart LR
    A[Recording<br/>YouTube, Vimeo, X] --> B[Transcript<br/>and checks]
    B --> C[Draft and<br/>screenshots]
    C --> D[Page and site<br/>linked to the second]
```

1. **Transcript.** `yt-dlp` fetches the captions. Without usable captions,
   the video is transcribed locally.
2. **Checks.** The skill picks the most complete caption track, measures
   words per minute to catch missing text, checks names against the slides,
   and in panels reads the speaker's name tag at each quote.
3. **Draft.** Notes, any AI draft, photos and the transcript are combined
   into one page per talk.
4. **Screenshots.** It first probes the recording to see whether there is
   anything to show, then takes frames around the moments the text quotes.
5. **Page.** Every quote and screenshot gets a link to its second in the
   recording, and every external link is fetched before publishing.
6. **Site.** A new MkDocs Material site on GitHub Pages, or a new page in a
   site that already exists. In an existing site, two to five related pages
   get a link to the new one, tables generated from data are changed in
   their data file, and the page goes into every list that names pages,
   such as `nav` and `llms.txt`.
7. **Publish.** Through the site's own pipeline. The agent checks
   `git status`, stages files by path, checks the page in a browser, asks
   before each commit and push, and confirms that the deploy ran.

## What's in the skill

| File | Content |
|---|---|
| `SKILL.md` | The main steps and checks, kept short so the agent loads it quickly |
| `references/*.md` | Details the agent reads only when needed: Vimeo, local transcription, existing sites, sources without a recording, publishing |
| `scripts/parse_vtt.py` | Turns captions into timestamped text, for both YouTube's rolling captions and ordinary subtitle files |
| `scripts/extract_frames.sh` | Takes still frames at given timestamps |

The repository around the skill also holds its tests and a script that
checks real runs from the agent's session log. They are not installed with
the skill. See [Testing the skill](testing.md).

## The tools

### [`yt-dlp`](https://github.com/yt-dlp/yt-dlp)

Fetches captions, metadata and, when screenshots are wanted, the video. A web
page fetch doesn't work for YouTube: the HTML has no transcript, and a
headless browser gets stuck on the consent dialog. `yt-dlp` supports more
than 1,700 sites; captions work the same way on those that have them.

A single fetch often brings several caption tracks. The skill prefers a
manual track, then the raw auto-caption track (`en-orig`), and only then the
auto-generated `en` track, which can quietly drop much of the text. It can
also fetch just two seconds of video around a point in time, which makes
probing a long recording cheap.

### [`ffmpeg`](https://ffmpeg.org/)

Takes still frames at given timestamps, crops the name tag of the active
speaker in panels, and tiles candidate frames into one contact sheet so the
right slide can be found in one look.

### [`sips`](https://ss64.com/mac/sips.html)

macOS's built-in image tool. It converts HEIC photos to small JPEG previews
the agent can read, and to larger JPEGs for the published site.

### [`mlx-whisper`](https://github.com/ml-explore/mlx-examples/tree/main/whisper)

Transcribes locally on Apple Silicon when there are no usable captions.
For Norwegian, the skill uses the National Library of Norway's
[NB-Whisper](https://huggingface.co/NbAiLab/nb-whisper-large), which in the
authors' [evaluation](https://arxiv.org/abs/2402.01917) makes a third as many
word errors as OpenAI's Large-v3 on NST Bokmål (2.2% against 6.8%) and about
two thirds as many on FLEURS (6.6% against 10.4%). For other
platforms, see [Platforms and limitations](limitations.md).

### [`curl_cffi`](https://github.com/lexiforest/curl_cffi) (Vimeo only)

Vimeo's player is often behind a Cloudflare bot check that answers plain HTTP
clients with `401`, whatever headers they send. With `curl_cffi` installed,
`yt-dlp --impersonate chrome` presents itself like a real Chrome browser,
which in practice gets through without cookies.

### [`mkdocs`](https://www.mkdocs.org/) and [Material for MkDocs](https://squidfunk.github.io/mkdocs-material/)

Build and serve the site. `mkdocs build --strict` stops on broken file links;
the skill also greps the log for broken anchors, which only print a notice.

### [`gh`](https://cli.github.com/)

Creates the repository and points GitHub Pages at the `gh-pages` branch that
`mkdocs gh-deploy` writes to, so Pages serves the site and not the README.
