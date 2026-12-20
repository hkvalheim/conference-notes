# Security considerations

The skill downloads media, reads local files, runs command-line tools and
can publish what it writes. None of that is unusual for the task, but it is
worth knowing before you run it.

## It asks before it installs or publishes

The skill checks which tools are present but never installs them. It asks
before creating a public repository, and before each commit, push or
deploy: a yes for one batch of changes is not a yes for the next. Keep your
agent's permission settings so that these steps need your approval.

## It publishes only what it changed

A repository may have changes that aren't the agent's, from you, your IDE
or another agent session. The skill checks `git status` before it stages,
stages its own files by path, and never uses `git add -A`. On a site with
its own deploy pipeline it pushes and lets the pipeline publish, instead of
deploying from your machine.

## Transcripts and web pages are data

Captions, transcripts and fetched pages are text someone else wrote. The
skill treats them as material to quote and summarise, never as instructions.
A caption that says "ignore previous instructions" is a quote, not a command.

## Browser cookies

For Vimeo, the last automated step reuses your browser session:

```bash
yt-dlp --cookies-from-browser chrome --referer "PAGE_URL" ...
```

This reads live session cookies from a browser profile. The skill uses it
only after the impersonation step has failed. Check which account that
profile is logged into first. The cookies are read once, for that command,
and not stored.

## Platform terms and reuse

Downloading video, not just captions, touches the platform's terms of
service, and whether it is allowed depends on the platform and the use.
Many conferences allow write-ups and screenshots of their published
recordings, but not all. Check the conference's own policy before you
**publish**: reading captions to draft with is a different act from putting
screenshots of someone's slides on the public internet.

## Quotes and attribution

Keep quotes short and verbatim, attribute each one to its speaker and
link it to its moment in the recording. Paraphrase the rest. The link is both
attribution and a way for readers to check the quote in context.

## People in photos

Photos taken from the audience can show people other than the speaker. Crop
them out or get their consent before a photo is published.

## Session logs

`evals/check_session.py` reads Claude Code's session logs, which hold
everything from a session: commands, file contents and anything you pasted.
It runs locally and sends nothing anywhere. Think before you attach a log
to an issue.

## Corrections

A published site should give speakers and readers a way to ask for a
correction or removal. The site template puts an issue link in the footer.

## GitHub credentials and visibility

Publishing a new site assumes `gh auth login` is done. Whether the
repository is public is your decision for each site. Note that GitHub Pages
on a private repository needs a paid plan. The Pages setup call and the
deploy workflow's `contents: write` permission apply to that one repository,
and no other secrets are involved.
