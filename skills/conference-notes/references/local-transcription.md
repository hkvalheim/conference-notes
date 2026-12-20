# Local transcription

Use local transcription when a source has no captions (Vimeo, most
self-hosted recordings) or when its captions are unusable (garbled, or
missing a large share of the words).

## Contents

- Apple Silicon: mlx-whisper
- Choose the model explicitly
- Norwegian: NB-Whisper
- Other platforms
- After transcription

## Apple Silicon: mlx-whisper

[`mlx-whisper`](https://github.com/ml-explore/mlx-examples/tree/main/whisper)
runs Whisper on the GPU through Apple's MLX framework and is much faster than
CPU-only Whisper.

```bash
python3 -m pip install mlx-whisper     # in a venv
mlx_whisper media/TALK-SLUG/source.mp4 --language en \
  --model mlx-community/whisper-large-v3-mlx \
  --output-format vtt --output-dir media/TALK-SLUG/
```

Set `--language` to the talk's language, and check what that language is
first. A wrong `--language` doesn't fail: Whisper translates into the
language you named, and the result reads like a real transcript. In one
test an English JavaZone talk run with `--language no` came out in
Norwegian ("kubeinertes løpetid" for "Kubernetes runtime"), so every quote
from it would have been invented. A Norwegian speaker name or a Norwegian
conference says nothing about the language of the talk.

Detect the language on 30 seconds of audio, with a standard Whisper model
and no `--language`:

```bash
ffmpeg -y -loglevel error -ss 300 -t 30 -i media/TALK-SLUG/source.mp4 -vn /tmp/lang.wav
mlx_whisper /tmp/lang.wav --model mlx-community/whisper-large-v3-turbo \
  --output-format txt --output-dir /tmp/lang 2>&1 | grep "Detected language"
```

Don't detect with NB-Whisper: it reported "Norwegian" for the same English
audio. Pick the start time after any intro music or host. After a full run,
a words-per-minute figure well below 130 and technical terms translated
word for word are signs that the language was wrong.

A model in `~/.cache/huggingface/hub` does not mean the CLI is installed. The
models stay cached after the venv that installed `mlx_whisper` is gone, so
check `command -v mlx_whisper` before you plan around it.

If a new venv has no working `pip` (seen with a very new Homebrew Python:
`ensurepip` reports success, but `python -m pip` fails), create the venv with
the previous Python version instead.

## Choose the model explicitly

The Python API defaults to `mlx-community/whisper-tiny`, which is fine for a
quick test and weak for real work. Always pass `--model`, and use a large
model for anything you will quote.

## Norwegian: NB-Whisper

For Norwegian, use [NB-Whisper](https://huggingface.co/NbAiLab/nb-whisper-large)
from the National Library of Norway. It is fine-tuned on about 66,000 hours
of Norwegian speech (NRK subtitles, Storting speeches, the NST database and
audiobooks). In the authors'
[evaluation](https://arxiv.org/abs/2402.01917), NB-Whisper Large reaches a
word error rate of 2.2% on NST Bokmål, against 6.8% for OpenAI's Large-v3,
and 6.6% against 10.4% on FLEURS Bokmål.

The difference shows on names. In a test on a five-minute Norwegian talk,
`whisper-large-v3-mlx` wrote the energy minister's name as "Terje Åsland"
(correct: Aasland) and "Mathilde Tubring-Edde" (correct: Tybring-Gjedde).

There is no ready-made MLX version, so convert it once per machine. First
check whether `~/.cache/mlx-models/nb-whisper-large-mlx/` already exists.

```bash
python3 -m venv /tmp/whisper-convert-venv
source /tmp/whisper-convert-venv/bin/activate
pip install -q mlx-whisper torch transformers huggingface_hub tqdm

curl -s -o /tmp/mlx_convert.py \
  https://raw.githubusercontent.com/ml-explore/mlx-examples/main/whisper/convert.py

python3 /tmp/mlx_convert.py \
  --torch-name-or-path NbAiLab/nb-whisper-large \
  --mlx-path ~/.cache/mlx-models/nb-whisper-large-mlx \
  --dtype float16
```

`convert.py` writes `model.safetensors`. Current `mlx-whisper` loads that
name. Older versions only looked for `weights.safetensors` and failed with
`[load_npz] Input must be a zip file`. If you see that error, rename the file
to `weights.safetensors` or upgrade `mlx-whisper`.

Conversion needs `torch` and `transformers` (a few GB, once, in a throwaway
venv). Transcription afterwards only needs `mlx-whisper`:

```bash
mlx_whisper media/TALK-SLUG/source.mp4 --language no \
  --model ~/.cache/mlx-models/nb-whisper-large-mlx \
  --output-format vtt --output-dir media/TALK-SLUG/
```

Use it only for talks you have checked are in Norwegian (see above). It
runs as fast as `whisper-large-v3-mlx` on the same machine (about 46
seconds for a five-minute clip on an M4).

**Don't use `NbAiLab/nb-whisper-large-distil-turbo-beta` to save time.** It
runs about three times faster, but in a direct test on the same clip it
dropped several whole sentences near the end and produced garbled text for
roughly the last 15% of the audio. The published figures are for the full
`large` model and don't apply to the distilled beta.

For other lower-resource languages, look for a national or domain fine-tune
on Hugging Face before settling for the general model, and check it on a
real recording rather than trusting benchmark numbers alone.

## Other platforms

This skill has only been tested with `mlx-whisper` on Apple Silicon. On
Linux or Windows, use another Whisper implementation, such as
[faster-whisper](https://github.com/SYSTRAN/faster-whisper) or
[whisper.cpp](https://github.com/ggml-org/whisper.cpp), and have it write
WebVTT. The steps after transcription are the same.

## After transcription

Convert the `.vtt` with `parse_vtt.py --all-lines`. Whisper writes full
sentences per cue, and the default mode (made for YouTube's rolling captions)
would drop the first line of two-line cues.

Then check names and products against slides, the program and the speakers'
own pages, exactly as for captions.
