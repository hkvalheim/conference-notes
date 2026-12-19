# Golden caption fixtures

Each `.vtt` here has a `.expected.txt` next to it: the exact output
`parse_vtt.py` must produce. `tests/test_golden.py` checks every pair.

The caption *formats* are copied from real files (YouTube's rolling
auto-captions, `mlx_whisper --output-format vtt`, and a manual upload), but
the *text* is written for these tests, so the repo holds no third-party
transcripts. Each fixture carries one thing that broke or could break:

| Fixture | Mode | What it guards |
|---|---|---|
| `youtube-rolling.en-orig.vtt` | default | rolling dedupe, `&gt;&gt;` speaker changes and `&amp;`, `[Applause]`, a cue past one hour |
| `mlx-whisper.no.vtt` | `--all-lines` | Whisper's `MM:SS.mmm` times, a cue that crosses one hour, a repeated cue, Norwegian letters |
| `manual-two-line.en-US.vtt` | `--all-lines` | cue numbers, two-line cues, `<i>` tags, an escaped `&lt;` that must not be read as a tag |

When a change to the parser is meant to change output, regenerate with
`UPDATE_GOLDEN=1 python3 -m pytest tests/test_golden.py`, then read the
diff of the `.expected.txt` files before committing it.
