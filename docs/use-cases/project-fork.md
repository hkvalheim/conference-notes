# Use case: a project-local fork

Not every write-up needs a new site. The
[**SDLC knowledge base**](https://hkvalheim.github.io/sdlc/) is a Norwegian
site about agentic software development with a blog of more than 80 posts,
many of them built from talks with this skill. Scaffolding a second site
there would make no sense, so the repository keeps its own adapted copy at
`.claude/skills/conference-notes/`.

## What the fork changes

The transcript and screenshot steps are the same as in the general skill.
The fork replaces what happens after them:

- It writes one post into the existing `docs/blog/posts/`, with the site's
  front matter, and ends every post with the same four sections.
- It adds two to five cross-links from the new post into the site's existing
  architecture, best-practice and glossary pages, and lists each edit in the
  post.
- It adds each source to a data file that drives the site's reading list.
- It brings its own copies of `parse_vtt.py` and `extract_frames.sh`, so it
  works on a machine without the general skill.
- It sets the site's own image quality and naming, and checks the recording
  date against the upload date.

## What it taught the general skill

Running the skill on dozens of talks in one site surfaced most of the checks
now in the general version: choosing the `en-orig` caption track, reading
speakers' name tags in panels, computing anchors for Norwegian headings,
cheap probing with two-second downloads, and pixel-matching when adding
timestamp links to published images. Since 1.2.0 its rules for
cross-linking, generated pages and publishing to a live site are in the
general skill too; the fork keeps only what is specific to this site.

See [Extending the skill](../extending.md) to set up a fork in your own
repository.
