#!/usr/bin/env python3
"""Turn WebVTT captions into plain text with one [HH:MM:SS] timestamp per line.

Two caption shapes need different handling:

* Auto-captions (YouTube's rolling format, including the .en-orig track)
  repeat the previous line at the top of every cue and add the new words
  below it. The default mode keeps only the last line of each cue and drops
  repeats, which gives each sentence once, without gaps. A global dedupe of
  all lines leaves gaps instead.
* Manual or uploaded captions (and Whisper output) put a full sentence in
  each cue, sometimes over two lines. Use --all-lines for those: it joins
  every line of a cue instead of keeping only the last one.

Pass a directory to convert every *.vtt file in it, all languages and
tracks, so that tracks for the same video can be compared side by side.
The JSON summary on stdout gives the line and word count for each output.
With --duration (the video's length in seconds) it also gives words per
minute. Conversational English runs at roughly 130-160, and a figure well
below that means the track is missing text.

HTML entities are decoded: YouTube writes '&gt;&gt;' for a change of
speaker, which comes out as '>>'.
"""
import argparse
import glob
import html
import json
import os
import re
import sys

CUE_TIME = re.compile(r'((?:\d+:)?\d+:\d+[.,]\d+)\s*-->')
TAG = re.compile(r'<[^>]+>')


def ts_to_secs(ts):
    parts = ts.split(':')
    if len(parts) == 3:
        h, m, s = parts
    else:
        h, m, s = 0, *parts
    return int(h) * 3600 + int(m) * 60 + float(s.replace(',', '.'))


def secs_to_ts(secs):
    hh, rem = divmod(int(secs), 3600)
    mm, ss = divmod(rem, 60)
    return f"{hh:02d}:{mm:02d}:{ss:02d}"


def parse_vtt(vtt_path, start_ts=None, end_ts=None, all_lines=False):
    start_sec = ts_to_secs(start_ts) if start_ts else 0
    end_sec = ts_to_secs(end_ts) if end_ts else float('inf')

    with open(vtt_path, encoding='utf-8') as f:
        content = f.read().replace('\r\n', '\n')

    results = []
    for block in re.split(r'\n\n+', content):
        lines = block.strip().split('\n')
        ts_index = next((i for i, l in enumerate(lines) if '-->' in l), None)
        if ts_index is None:
            continue
        m = CUE_TIME.match(lines[ts_index].strip())
        if not m:
            continue
        cue_start = ts_to_secs(m.group(1))
        if not (start_sec <= cue_start <= end_sec):
            continue
        # Tags are stripped before unescaping, so an escaped '&lt;' in the text survives.
        text_lines = [html.unescape(TAG.sub('', l)).strip() for l in lines[ts_index + 1:]]
        text_lines = [t for t in text_lines if t]
        if not text_lines:
            continue
        text = ' '.join(text_lines) if all_lines else text_lines[-1]
        results.append((cue_start, text))

    deduped = []
    prev = None
    for sec, text in results:
        if text != prev:
            deduped.append(f"[{secs_to_ts(sec)}] {text}")
            prev = text
    return deduped


def default_out_path(vtt_path):
    # Talk.en.vtt -> Talk.txt (as in earlier versions);
    # Talk.en-orig.vtt -> Talk.en-orig.txt, so tracks don't overwrite each other.
    base = re.sub(r'\.vtt$', '', vtt_path)
    base = re.sub(r'\.en$', '', base)
    return base + '.txt'


def word_count(lines):
    return sum(len(re.sub(r'^\[[\d:]+\]\s*', '', l).split()) for l in lines)


def process_file(vtt_path, start_ts=None, end_ts=None, out_path=None,
                 all_lines=False, duration=None):
    lines = parse_vtt(vtt_path, start_ts, end_ts, all_lines)
    out_path = out_path or default_out_path(vtt_path)
    with open(out_path, 'w', encoding='utf-8') as f:
        f.write('\n'.join(lines) + ('\n' if lines else ''))
    words = word_count(lines)
    summary = {"input": vtt_path, "output": out_path,
               "lines": len(lines), "words": words}
    if duration:
        summary["words_per_minute"] = round(words * 60 / duration)
    print(f"Wrote: {out_path} ({len(lines)} lines, {words} words)", file=sys.stderr)
    return summary


def main(argv=None):
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('input', help='A .vtt file, or a directory of .vtt files')
    parser.add_argument('--start', help='Only cues from this HH:MM:SS on (single file)')
    parser.add_argument('--end', help='Only cues up to this HH:MM:SS (single file)')
    parser.add_argument('--out', help='Output path (single file)')
    parser.add_argument('--all-lines', action='store_true',
                        help='Join every line of a cue: for manual captions and Whisper output')
    parser.add_argument('--duration', type=float,
                        help="The video's length in seconds, to report words per minute")
    args = parser.parse_args(argv)

    if os.path.isdir(args.input):
        if args.start or args.end or args.out:
            print("--start/--end/--out need a single .vtt file, not a directory", file=sys.stderr)
            return 1
        vtt_files = sorted(glob.glob(os.path.join(args.input, '*.vtt')))
        if not vtt_files:
            print(f"No .vtt files found in {args.input}", file=sys.stderr)
            return 1
        written = [process_file(v, all_lines=args.all_lines, duration=args.duration)
                   for v in vtt_files]
    else:
        written = [process_file(args.input, args.start, args.end, args.out,
                                args.all_lines, args.duration)]

    print(json.dumps(written))
    return 0


if __name__ == '__main__':
    sys.exit(main())
