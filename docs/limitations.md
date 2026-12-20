# Platforms and limitations

## Tested with

The skill was last run end to end with:

| Component | Version |
|---|---|
| macOS on Apple Silicon (M4) | 26.6 |
| Claude Code | 2.1 |
| yt-dlp | 2026.08.19 |
| ffmpeg | 9.0 |
| MkDocs / Material for MkDocs | 1.6 / 9.8 |
| GitHub CLI (`gh skill`) | 2.108 |
| Python | 3.13 and 3.14 |

The installation paths for GitHub Copilot follow GitHub's documentation;
a full run in Copilot CLI has not been recorded here yet.

Newer versions should work. YouTube changes often, so `yt-dlp` in particular
should be kept current.

## macOS first

Two steps use macOS-specific tools:

| Step | On macOS | Elsewhere |
|---|---|---|
| HEIC photos to JPEG | `sips`, built in | `heif-convert` (libheif) or ImageMagick |
| Local transcription | `mlx-whisper` on Apple Silicon | [faster-whisper](https://github.com/SYSTRAN/faster-whisper) or [whisper.cpp](https://github.com/ggml-org/whisper.cpp), writing WebVTT |

Everything else (`yt-dlp`, `ffmpeg`, MkDocs, `gh`) runs the same on Linux and
Windows. The alternatives in the table have not been tested with this skill.

## What it doesn't do

- **Speaker labels.** Captions don't say who is talking. In panels and
  webinars, the skill reads the speaker's name tag from the video at each
  quote. Audio-only sources with several voices need a human check.
- **Slide decks without a recording.** A PDF deck is a different job from
  taking frames from a video. The skill says so instead of forcing it.
- **Private or paid recordings.** It uses what you can already open. For
  Vimeo it can reuse your browser session, but only after the other steps
  fail, and only with your consent.
- **Judgement about reuse.** It reminds you to check the conference's terms
  for recordings and screenshots, but the decision to publish is yours.

## Known rough edges

- YouTube's caption endpoint sometimes answers `429 Too Many Requests`,
  often for the auto-generated `en` track only. The skill retries, asks for
  the tracks by name, and checks which files were written instead of
  trusting the error line. The `en-orig` track usually comes through.
- Local transcription with the wrong `--language` translates instead of
  failing. The skill detects the language on a short clip first, with a
  standard Whisper model, since NB-Whisper reports Norwegian for English
  audio.
- Auto-captions spell unfamiliar names as they sound. The skill checks them
  against slides and official pages, which takes a few extra minutes per
  talk.
- Homebrew's `ffmpeg` is often built without `drawtext`, so contact sheets
  have no labels. The tile order is the label.
