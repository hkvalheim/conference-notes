# Vimeo: download, transcript and frames

Vimeo differs from YouTube in two ways. It usually ships no captions, so
the transcript comes from local transcription. And its player endpoint is
often behind a Cloudflare bot check that answers plain HTTP clients (curl,
or `yt-dlp` without impersonation) with a `401`, whatever headers they send.

Work through the steps in order and stop at the first one that gives you a
local video file. Everything after that is the same as for any other source.

## Contents

- Step 1: find the video ID
- Step 2: download with browser impersonation
- Step 3: reuse browser cookies
- Step 4: manual download
- Step 5: transcript and frames
- Linking to a moment

## Step 1: find the video ID

If you have a Vimeo URL or ID, go to Step 2. If you only have a page that
embeds the video, such as a conference program, that page is often a
JavaScript app whose raw HTML has no video reference. Don't scrape the
rendered page. Look for the data the app itself loads:

```bash
curl -s -A "Mozilla/5.0" "PAGE_URL" -o /tmp/page.html
grep -o 'src="[^"]*\.js"' /tmp/page.html

curl -s -A "Mozilla/5.0" "https://SITE/assets/BUNDLE.js" -o /tmp/bundle.js
grep -o 'https\?://[a-zA-Z0-9./_-]*' /tmp/bundle.js | sort -u | grep -iE 'vimeo|api'
```

Many conference sites have a public JSON feed for their own front end (a
`/public/...` or `/api/...` path). It usually gives the Vimeo ID together
with title, speaker and abstract for every talk at once.

## Step 2: download with browser impersonation

`yt-dlp --impersonate chrome` uses `curl_cffi` to make the request look like
a real Chrome connection. In practice that passes the bot check without
cookies or a browser step:

```bash
python3 -m pip install curl_cffi      # in a venv

yt-dlp --impersonate chrome --referer "PAGE_URL_THAT_EMBEDS_THE_VIDEO" \
  -o "media/TALK-SLUG/source.%(ext)s" "https://player.vimeo.com/video/VIDEO_ID"
```

Use the `player.vimeo.com/video/VIDEO_ID` form. The `vimeo.com/VIDEO_ID` form
goes through yt-dlp's web client, which needs a logged-in account and fails
with "The web client only works when logged-in" even when impersonation
works.

Once this works for one talk on a site, it usually works for all of them.

## Step 3: reuse browser cookies

If Step 2 still gets a `401`, ask the user to open the embedding page once in
their own browser and let the player load. Then reuse that session:

```bash
yt-dlp --cookies-from-browser chrome --referer "PAGE_URL" \
  -o "media/TALK-SLUG/source.%(ext)s" "https://vimeo.com/VIDEO_ID"
```

This reads live cookies from the browser profile. Use it only after Step 2
has failed, and check which account that profile is logged into first.

## Step 4: manual download

Tell the user exactly which URL to open and where to save the file, for
example: "open https://vimeo.com/VIDEO_ID, download or screen-record it, and
save it as `media/TALK-SLUG/source.mp4`."

## Step 5: transcript and frames

Transcribe the local file as described in
[local-transcription.md](local-transcription.md), then convert the `.vtt`
with `parse_vtt.py --all-lines` (Whisper writes full sentences per cue, not
rolling captions).

Screenshots follow the same rules as for YouTube in `SKILL.md`: pick moments
from quotes already in the write-up, and extract them with
`scripts/extract_frames.sh`.

## Linking to a moment

Link quotes and screenshots to the canonical page with a time fragment, not
to the `player.vimeo.com` URL used for downloading:
`https://vimeo.com/VIDEO_ID#t=90s`.
