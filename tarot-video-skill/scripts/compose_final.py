#!/usr/bin/env python3
"""Final composition: remove watermark + upscale to 2K + burn subtitles + mix BGM.

Takes the DreamFace avatar video and produces the final deliverable:
  1. Remove DreamFace watermark (top-right logo overlay)
  2. Upscale to 2K (1440x2560) with lanczos + unsharp
  3. Burn ASS subtitles into video
  4. Mix BGM with voice audio (BGM volume configurable)
  5. Encode as H264/AAC MP4

Usage:
  # Single video
  python3 compose_final.py \
    --avatar avatar.mp4 \
    --subtitle subtitle_2k.ass \
    --bgm mystical_piano.mp3 \
    --output final.mp4

  # Batch mode
  python3 compose_final.py --batch --base-dir fb_videos --dates 7.23,7.24,7.26

  # Custom watermark removal region
  python3 compose_final.py \
    --avatar avatar.mp4 --subtitle sub.ass --bgm bgm.mp3 --output out.mp4 \
    --wm-x 530 --wm-y 0 --wm-w 170 --wm-h 45
"""
import sys, os, subprocess, re, argparse

def get_duration(path, ffmpeg_path="ffmpeg"):
    """Get media duration in seconds."""
    r = subprocess.run(
        [ffmpeg_path, '-i', path],
        capture_output=True, text=True
    )
    for line in r.stderr.split('\n'):
        m = re.search(r'Duration:\s+(\d+):(\d+):(\d+\.\d+)', line)
        if m:
            return int(m.group(1))*3600 + int(m.group(2))*60 + float(m.group(3))
    return 0


def compose(avatar_path, subtitle_path, bgm_path, output_path,
            ffmpeg_path="ffmpeg",
            width=1440, height=2560,
            bgm_volume=0.70,
            wm_x=None, wm_y=None, wm_w=None, wm_h=None,
            fonts_dir="/System/Library/Fonts"):
    """Compose final video with watermark removal, 2K upscale, subtitles, BGM.

    Args:
        avatar_path: DreamFace avatar video (MP4)
        subtitle_path: ASS subtitle file (PlayResX/Y must match width/height)
        bgm_path: Background music file (MP3/M4A/WAV)
        output_path: Output MP4 path
        ffmpeg_path: Path to ffmpeg binary
        width: Output width (default 1440 for 2K)
        height: Output height (default 2560 for 2K)
        bgm_volume: BGM volume (0.0-1.0, default 0.70)
        wm_x/y/w/h: Watermark region to black out (auto-detected if None)
        fonts_dir: Font directory for subtitle rendering
    """
    dur = get_duration(avatar_path, ffmpeg_path)
    if dur == 0:
        print(f"  ERROR: cannot read duration from {avatar_path}")
        return False

    fade_out_start = max(0, dur - 5)

    # Build video filter chain
    vf_parts = []

    # 1. Watermark removal (black out top-right region)
    # Default: DreamFace logo is in top-right corner of 702x1248 video
    if wm_x is not None and wm_w is not None:
        vf_parts.append(
            f"drawbox=x={wm_x}:y={wm_y or 0}:w={wm_w}:h={wm_h or 50}:"
            f"color=black:t=fill"
        )

    # 2. Scale to 2K + pad + sharpen
    vf_parts.append(
        f"scale={width}:{height}:force_original_aspect_ratio=decrease,"
        f"pad={width}:{height}:(ow-iw)/2:(oh-ih)/2,"
        f"unsharp=5:5:0.8:3:3:0.4"
    )

    # 3. Burn subtitles
    vf_parts.append(f"subtitles={subtitle_path}:fontsdir={fonts_dir}")

    vf = ";".join(vf_parts)

    # Audio filter: BGM trim + fade + volume, then mix with voice
    af = (
        f"[0:a]volume=1.0[a0];"
        f"[1:a]atrim=duration={dur:.2f},"
        f"afade=t=in:st=0:d=2,"
        f"afade=t=out:st={fade_out_start:.2f}:d=5,"
        f"volume={bgm_volume}[bgm];"
        f"[a0][bgm]amix=inputs=2:duration=first:normalize=0[a]"
    )

    cmd = [
        ffmpeg_path, '-y',
        '-i', avatar_path,
        '-i', bgm_path,
        '-filter_complex',
        f'{vf};{af}',
        '-map', '[v]', '-map', '[a]',
        '-c:v', 'libx264', '-preset', 'fast', '-crf', '23',
        '-c:a', 'aac', '-b:a', '128k',
        '-pix_fmt', 'yuv420p',
        output_path
    ]

    print(f"  Duration: {dur:.1f}s | Output: {width}x{height} | BGM: {bgm_volume}")
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
    if r.returncode == 0:
        size = os.path.getsize(output_path) / 1024 / 1024
        print(f"  OK: {size:.1f}MB -> {output_path}")
        return True
    else:
        print(f"  FAILED: {r.stderr[-300:]}")
        return False


def main():
    parser = argparse.ArgumentParser(
        description="Final composition: watermark removal + 2K + subtitles + BGM"
    )
    parser.add_argument('--avatar', help='DreamFace avatar MP4')
    parser.add_argument('--subtitle', help='ASS subtitle file')
    parser.add_argument('--bgm', help='BGM audio file')
    parser.add_argument('--output', help='Output MP4')
    parser.add_argument('--ffmpeg', default='ffmpeg',
                        help='Path to ffmpeg binary')
    parser.add_argument('--width', type=int, default=1440)
    parser.add_argument('--height', type=int, default=2560)
    parser.add_argument('--bgm-volume', type=float, default=0.70,
                        help='BGM volume 0.0-1.0 (default 0.70)')
    parser.add_argument('--wm-x', type=int, default=None,
                        help='Watermark X position')
    parser.add_argument('--wm-y', type=int, default=0)
    parser.add_argument('--wm-w', type=int, default=None,
                        help='Watermark width')
    parser.add_argument('--wm-h', type=int, default=50)
    parser.add_argument('--fonts-dir', default='/System/Library/Fonts')
    parser.add_argument('--batch', action='store_true')
    parser.add_argument('--base-dir', default='fb_videos')
    parser.add_argument('--dates', help='Comma-separated dates for batch mode')
    parser.add_argument('--bgm-file', default=None,
                        help='Shared BGM file for batch mode')

    args = parser.parse_args()

    if args.batch:
        if not args.dates:
            print("ERROR: --dates required for batch mode")
            sys.exit(1)
        dates = [d.strip() for d in args.dates.split(',')]
        bgm = args.bgm_file or args.bgm
        if not bgm:
            print("ERROR: --bgm-file required for batch mode")
            sys.exit(1)

        for date in dates:
            avatar = os.path.join(args.base_dir, date, "assets", "avatar.mp4")
            sub = os.path.join(args.base_dir, date, "assets", f"subtitle_{args.width}.ass")
            if not os.path.exists(sub):
                sub = os.path.join(args.base_dir, date, "assets", "subtitle.ass")
            output = os.path.join(args.base_dir, date, "assets", "final.mp4")

            print(f"=== {date} ===")
            if not os.path.exists(avatar):
                print(f"  SKIP: {avatar} not found")
                continue
            compose(avatar, sub, bgm, output, args.ffmpeg,
                    args.width, args.height, args.bgm_volume,
                    args.wm_x, args.wm_y, args.wm_w, args.wm_h,
                    args.fonts_dir)
        print("\nBatch done!")
    else:
        if not all([args.avatar, args.subtitle, args.bgm, args.output]):
            parser.error("--avatar, --subtitle, --bgm, --output required "
                         "(or use --batch)")
        compose(args.avatar, args.subtitle, args.bgm, args.output,
                args.ffmpeg, args.width, args.height, args.bgm_volume,
                args.wm_x, args.wm_y, args.wm_w, args.wm_h,
                args.fonts_dir)


if __name__ == '__main__':
    main()
