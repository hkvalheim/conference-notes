# Installation

All three options install the same folder, `skills/conference-notes/`:
`SKILL.md`, its `references/` and its two helper scripts.

## Option 1: `gh skill install`

Needs GitHub CLI 2.90.0 or later. `gh skill` is in public preview and may
change. It writes where the skill came from (repository, ref and tree SHA)
into the installed copy's front matter.

```bash
gh skill install hkvalheim/conference-notes conference-notes \
  --agent claude-code --scope user
```

`--scope` defaults to `project`, which installs into the repository you are
standing in. `--scope user` makes the skill available in every project.
`--agent` picks the folder: `claude-code` for `~/.claude/skills`,
`github-copilot` for `~/.copilot/skills`, and `universal` for
`~/.agents/skills`, which several tools read. `gh skill install --help`
lists every supported agent.

To stay on a tagged release, add its version, for example
`conference-notes@v1.2.0`, or pass `--pin v1.2.0`. The tags are listed under
[Releases](https://github.com/hkvalheim/conference-notes/releases).

To update later:

```bash
gh skill update --dry-run   # what would change
gh skill update --all
```

A pinned install is left alone until you pass `--unpin`.

### The second skill: `rule-ablation`

Since 1.3.0 the repository also has `skills/rule-ablation/`. It tests
whether a rule in an agent's instructions changes what the agent does, by
running the same task with and without the rule in isolated git worktrees.
It doesn't depend on `conference-notes` and installs on its own:

```bash
gh skill install hkvalheim/conference-notes rule-ablation \
  --agent claude-code --scope user
```

It needs Python 3.11 or later and git. `install.sh` (option 3) installs only
`conference-notes`.

## Option 2: `npx skills add`

Needs Node.js 22.20 or later.

```bash
npx skills add hkvalheim/conference-notes
```

## Option 3: clone and `install.sh`

Use this to keep the repository on disk, update with `git pull`, or start a
project-local copy to adapt (see [Extending the skill](extending.md)).

```bash
git clone https://github.com/hkvalheim/conference-notes.git
cd conference-notes
./install.sh <target>
```

| Target | Installs to | Read by |
|---|---|---|
| `claude-code` | `~/.claude/skills` | Claude Code, all projects |
| `claude-code-project` | `<cwd>/.claude/skills` | Claude Code and GitHub Copilot, this project |
| `copilot` | `~/.copilot/skills` | GitHub Copilot, all projects |
| `copilot-agents` | `~/.agents/skills` | GitHub Copilot and other tools that use `.agents`, all projects |
| `copilot-project` | `<cwd>/.agents/skills` | GitHub Copilot, this project |
| `github-project` | `<cwd>/.github/skills` | GitHub Copilot, this project |
| `custom <dest>` | any folder you give | |

The paths follow [Claude Code's skills docs](https://code.claude.com/docs/en/skills)
and [GitHub's docs on agent skills](https://docs.github.com/en/copilot/how-tos/use-copilot-agents/coding-agent/create-skills).

`install.sh` replaces the installed copy with the one in the repository; it
never merges. Run it again after `git pull` to update.

## Dependencies

The skill checks for its tools before it starts (see "Prerequisites" in
`SKILL.md`). It never installs anything itself; see
[Security considerations](security.md) for why.

| Tool | Needed for |
|---|---|
| [`yt-dlp`](https://github.com/yt-dlp/yt-dlp) | Captions, metadata and video. Keep it up to date. |
| [`ffmpeg`](https://ffmpeg.org/) | Frames and contact sheets |
| `sips` (built into macOS) | HEIC to JPEG |
| [`mkdocs-material`](https://squidfunk.github.io/mkdocs-material/) | Building and previewing the site |
| [`gh`](https://cli.github.com/) | Creating the repository and setting up GitHub Pages (new sites only) |
| [`mlx-whisper`](https://github.com/ml-explore/mlx-examples/tree/main/whisper) | Local transcription on Apple Silicon (Vimeo, missing or bad captions) |
| [`curl_cffi`](https://github.com/lexiforest/curl_cffi) | Vimeo downloads |

On macOS with Homebrew:

```bash
brew install yt-dlp ffmpeg gh
python3 -m pip install --upgrade mkdocs-material

# only for Vimeo or local transcription, preferably in a venv
python3 -m pip install --upgrade curl_cffi mlx-whisper
```

On Linux and Windows, see [Platforms and limitations](limitations.md).
