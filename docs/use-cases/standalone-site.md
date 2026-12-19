# Use case: a standalone conference site

One conference, one new repository, one new MkDocs Material site, with the
skill's phases run as written.

Live example: **[javazone-2026](https://hkvalheim.github.io/javazone-2026/)**,
eight talks from JavaZone 2026 on AI-driven development.

## The job

- **Sources:** eight recordings, all on Vimeo, downloaded from
  `player.vimeo.com`. Vimeo had no captions for them, so every talk was
  transcribed locally with `mlx-whisper`: six Norwegian talks with
  `whisper-large-v3` and `whisper-large-v3-turbo`, and two English talks with
  the default `whisper-tiny`.
- **Screenshots:** 46 slide frames, each taken at a moment the text quotes
  and each with a link to that second in the recording.
- **Site:** one page per talk, an overview page, a reading list and a
  glossary linked from the talks. The `mkdocs.yml`, deploy workflow and
  GitHub Pages setup came from the skill's templates.

## What it taught the skill

The two English talks ran on `whisper-tiny` only because no model was given.
That is why the skill now says to always pass `--model`. For Norwegian talks
it now recommends [NB-Whisper](https://huggingface.co/NbAiLab/nb-whisper-large)
over `whisper-large-v3`, which in a separate test misspelled Norwegian names.

## When this is the right shape

Use it when there is no site to write into yet. If a site already exists and
the write-up should live inside it, use the
[project-local fork](project-fork.md) instead.
