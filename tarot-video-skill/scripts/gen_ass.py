#!/usr/bin/env python3
"""Generate phrase-level ASS subtitles from text + audio duration.

Splits text into natural clauses at commas/periods, distributes time
proportionally to word count. Each clause appears as one Dialogue line.
This matches the verified production output.

Usage:
  # Single file (720p)
  python3 gen_ass.py --text script.txt --audio voice.wav --output subtitle.ass

  # 2K version
  python3 gen_ass.py --text script.txt --audio voice.wav --output subtitle_2k.ass --res 1440

  # Batch mode
  python3 gen_ass.py --batch --base-dir fb_videos --dates 7.23,7.24,7.26
"""
import sys, os, subprocess, re, argparse

def get_audio_duration(wav_path, ffmpeg_path="ffmpeg"):
    r = subprocess.run(
        [ffmpeg_path, '-i', wav_path],
        capture_output=True, text=True
    )
    for line in r.stderr.split('\n'):
        m = re.search(r'Duration:\s+(\d+):(\d+):(\d+\.\d+)', line)
        if m:
            return int(m.group(1))*3600 + int(m.group(2))*60 + float(m.group(3))
    return 0

def format_ts(sec):
    h = int(sec // 3600)
    mi = int((sec % 3600) // 60)
    s = sec % 60
    return f"{h}:{mi:02d}:{s:05.2f}"

def text_to_clauses(text):
    """Split text into natural clauses at commas, periods, question marks.
    Returns list of clause strings."""
    lines = []
    for line in text.strip().split('\n'):
        line = line.strip()
        if not line:
            continue
        if re.match(r'^\d+\.\d+\s', line):
            continue
        lines.append(line)
    full = ' '.join(lines)
    # Split at commas, periods, question marks, exclamation marks, em-dashes
    # Keep the delimiter attached to the clause
    raw = re.split(r'(?<=[,.!?—])\s*', full)
    clauses = [c.strip() for c in raw if c.strip()]
    return clauses

def gen_ass(clauses, duration, title="Tarot Subtitle", resolution=720,
            fontsize=None, margin_v=None, margin_lr=None, wrap_style=None):
    """Generate ASS subtitle content with phrase-level grouping.

    Time is distributed proportionally to word count per clause,
    with a minimum of 1.5s per clause.
    """
    n = len(clauses)
    if n == 0:
        return ""

    # Resolution-dependent defaults (verified production values)
    # Note: style params are identical for both resolutions; only PlayResX/Y differs
    if resolution == 1440:
        height = 2560
    else:
        height = 1280
    fontsize = fontsize or 44
    margin_v = margin_v or 70
    margin_lr = margin_lr or 40
    wrap_style = wrap_style if wrap_style is not None else 0

    # Distribute time proportionally to word count
    word_counts = [len(c.split()) for c in clauses]
    total_words = sum(word_counts)
    # Each clause gets time proportional to its word count,
    # with a minimum of 1.5s
    min_time = 1.5
    min_total = min_time * n
    remaining = max(0, duration - min_total)
    times = []
    for wc in word_counts:
        t = min_time + remaining * (wc / total_words)
        times.append(t)

    # Adjust to fit exact duration
    total_alloc = sum(times)
    if total_alloc > 0:
        scale = duration / total_alloc
        times = [t * scale for t in times]

    lines = [
        "[Script Info]",
        f"Title: {title}",
        "ScriptType: v4.00+",
        f"PlayResX: {resolution}",
        f"PlayResY: {height}",
        f"WrapStyle: {wrap_style}",
        "",
        "[V4+ Styles]",
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, "
        "OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, "
        "ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, "
        "Alignment, MarginL, MarginR, MarginV, Encoding",
        f"Style: Default,Helvetica,{fontsize},"
        "&H00FFFFFF,&H000000FF,&H00000000,&H40000000,"
        f"0,1,0,0,100,100,0,0,1,1.5,2,2,"
        f"{margin_lr},{margin_lr},{margin_v},1",
        "",
        "[Events]",
        "Format: Layer, Start, End, Style, Name, MarginL, MarginR, "
        "MarginV, Effect, Text",
    ]

    t = 0.0
    for i, clause in enumerate(clauses):
        start = t
        end = min(t + times[i], duration)
        # Escape ASS special chars
        text = clause.replace('{', '').replace('}', '')
        lines.append(
            f"Dialogue: 0,{format_ts(start)},{format_ts(end)},"
            f"Default,,0,0,0,,{text}"
        )
        t = end

    return '\n'.join(lines) + '\n'

def process_one(text_path, audio_path, output_path, ffmpeg_path="ffmpeg",
                resolution=720, title="Tarot Subtitle"):
    with open(text_path, 'r', encoding='utf-8') as f:
        text = f.read()
    dur = get_audio_duration(audio_path, ffmpeg_path)
    if dur == 0:
        print(f"  ERROR: cannot read duration from {audio_path}")
        return False
    clauses = text_to_clauses(text)
    if not clauses:
        print(f"  ERROR: no clauses parsed from {text_path}")
        return False
    ass = gen_ass(clauses, dur, title=title, resolution=resolution)
    with open(output_path, 'w', encoding='utf-8') as f:
        f.write(ass)
    print(f"  {len(clauses)} clauses, {dur:.1f}s -> {output_path}")
    return True

def main():
    parser = argparse.ArgumentParser(
        description="Generate phrase-level ASS subtitles"
    )
    parser.add_argument('--text', help='Input text file')
    parser.add_argument('--audio', help='Input audio file (WAV)')
    parser.add_argument('--output', help='Output ASS file')
    parser.add_argument('--res', type=int, default=720,
                        help='Target resolution width (720 or 1440, default 720)')
    parser.add_argument('--title', default='Tarot Subtitle')
    parser.add_argument('--ffmpeg', default='ffmpeg')
    parser.add_argument('--batch', action='store_true')
    parser.add_argument('--base-dir', default='fb_videos')
    parser.add_argument('--dates', help='Comma-separated dates (e.g. 7.23,7.24)')

    args = parser.parse_args()

    if args.batch:
        if not args.dates:
            print("ERROR: --dates required for batch mode")
            sys.exit(1)
        dates = [d.strip() for d in args.dates.split(',')]
        for date in dates:
            txt = os.path.join(args.base_dir, date, "script_short.txt")
            if not os.path.exists(txt):
                txt = os.path.join(args.base_dir, date, f"{date}_versi_indonesia.txt")
            audio = os.path.join(args.base_dir, date, "assets", "voice.wav")
            ass_out = os.path.join(args.base_dir, date, "assets", "subtitle.ass")
            print(f"=== {date} ===")
            if not os.path.exists(txt):
                print(f"  SKIP: {txt} not found")
                continue
            process_one(txt, audio, ass_out, args.ffmpeg, args.res,
                        title=f"{date} Tarot")
        print("\nBatch done!")
    else:
        if not all([args.text, args.audio, args.output]):
            parser.error("--text, --audio, --output required (or use --batch)")
        process_one(args.text, args.audio, args.output, args.ffmpeg,
                    args.res, args.title)

if __name__ == '__main__':
    main()
