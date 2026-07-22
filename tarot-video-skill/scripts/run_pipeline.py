#!/usr/bin/env python3
"""End-to-end pipeline runner: download → transcribe → (manual LLM) → TTS →
DreamFace → subtitle → compose.

Steps 3 (LLM rewrite) and 4 (TTS) and 5 (DreamFace) require Manyfy agent tools
and cannot be fully automated from CLI. This script handles the automatable
parts (1, 2, 6, 7) and prints instructions for the manual steps.

Usage:
  python3 run_pipeline.py --date 7.30 --url "https://facebook.com/..." --voice rizki.mp3 --image tarot.jpg
"""
import os, sys, subprocess, argparse

FFMPEG = os.path.expanduser("~/.manify/bin/ffmpeg")
PYTHON = sys.executable

def step(msg):
    print(f"\n{'='*60}")
    print(f"  {msg}")
    print(f"{'='*60}")

def run(cmd):
    print(f"  $ {' '.join(cmd)}")
    r = subprocess.run(cmd)
    return r.returncode == 0

def main():
    parser = argparse.ArgumentParser(description="Tarot video pipeline runner")
    parser.add_argument('--date', required=True, help='Date folder name (e.g. 7.30)')
    parser.add_argument('--url', required=True, help='Source video URL')
    parser.add_argument('--voice', required=True, help='Voice clone reference MP3')
    parser.add_argument('--image', required=True, help='Tarot still image (jpg/png)')
    parser.add_argument('--bgm', default='material/mystical_piano.mp3',
                        help='BGM file path')
    parser.add_argument('--base-dir', default='fb_videos',
                        help='Base output directory')
    parser.add_argument('--lang', default='id',
                        help='Source language code (id/zh/en)')
    parser.add_argument('--ffmpeg', default=FFMPEG)
    args = parser.parse_args()

    proj = os.path.join(args.base_dir, args.date)
    assets = os.path.join(proj, 'assets')
    os.makedirs(assets, exist_ok=True)

    # ─── Step 1: Download ───
    step("Step 1: Download source video")
    src_video = os.path.join(proj, f"{args.date}.mp4")
    src_audio = os.path.join(assets, "audio_source.wav")
    run([
        PYTHON, os.path.join('scripts', 'download_source.py'),
        args.url, '--output', src_video,
        '--extract-audio', '--audio-output', src_audio,
        '--ffmpeg', args.ffmpeg
    ])

    # ─── Step 2: Transcribe ───
    step("Step 2: Transcribe with Whisper")
    transcript = os.path.join(proj, f"{args.date}.txt")
    run([
        PYTHON, os.path.join('scripts', 'transcribe.py'),
        src_audio, transcript, args.lang, 'base'
    ])

    # ─── Step 3: LLM Rewrite (MANUAL) ───
    step("Step 3: LLM Rewrite (MANUAL — use Manyfy agent)")
    print(f"""
  Read the transcript at: {transcript}
  Generate two files:
    1. {proj}/{args.date}改编版.txt       (Chinese rewrite)
    2. {proj}/{args.date}_versi_indonesia.txt  (Indonesian polished version)

  Rewrite guidelines:
    - Opening 3s hook (e.g. "Ketika tiga kartu terbuka...")
    - 40-60s spoken length (~120-180 words)
    - End with engagement CTA ("Tulis di kolom komentar...")
    - Keep tarot card keywords (Emperor, Queen of Cups, etc.)
    - Save the TTS input as: {proj}/script_short.txt
""")

    # ─── Step 4: TTS (MANUAL — DreamAPI voice clone) ───
    step("Step 4: TTS Voice Synthesis (MANUAL — DreamAPI)")
    print(f"""
  Use DreamAPI voice clone:
    - Reference voice: {args.voice}
    - Input text: {proj}/script_short.txt
    - Output: {assets}/voice.wav
    - Expected: 24kHz mono PCM, 40-60s duration
""")

    # ─── Step 5: DreamFace Avatar (MANUAL — dream_avatar tool) ───
    step("Step 5: DreamFace Avatar (MANUAL — dream_avatar)")
    print(f"""
  Use dream_avatar tool:
    - Image: {args.image}  (copy to {assets}/tarot_img.jpeg)
    - Audio: {assets}/voice.wav
    - Output: {assets}/avatar.mp4
    - Prompt: "mystical tarot reader, soft lighting, vertical portrait"

  Note: avatar.mp4 will have DreamFace watermark (removed in Step 7)
""")

    # Copy image to assets
    import shutil
    img_dest = os.path.join(assets, "tarot_img.jpeg")
    if not os.path.exists(img_dest) and os.path.exists(args.image):
        shutil.copy(args.image, img_dest)
        print(f"  Copied image: {args.image} -> {img_dest}")

    # ─── Step 6: Generate subtitles ───
    step("Step 6: Generate ASS subtitles")
    indo_text = os.path.join(proj, f"{args.date}_versi_indonesia.txt")
    if os.path.exists(indo_text) and os.path.exists(os.path.join(assets, "voice.wav")):
        # 720p version
        run([
            PYTHON, os.path.join('scripts', 'gen_ass.py'),
            '--text', indo_text,
            '--audio', os.path.join(assets, 'voice.wav'),
            '--output', os.path.join(assets, 'subtitle.ass'),
            '--res', '720', '--ffmpeg', args.ffmpeg,
            '--title', f'{args.date} Tarot'
        ])
        # 2K version
        run([
            PYTHON, os.path.join('scripts', 'gen_ass.py'),
            '--text', indo_text,
            '--audio', os.path.join(assets, 'voice.wav'),
            '--output', os.path.join(assets, 'subtitle_2k.ass'),
            '--res', '1440', '--ffmpeg', args.ffmpeg,
            '--title', f'{args.date} Tarot'
        ])
    else:
        print(f"  SKIP: {indo_text} or voice.wav not found yet")
        print(f"  Run this step after completing Steps 3-5")

    # ─── Step 7: Final composition ───
    step("Step 7: Final composition (2K + watermark removal + subtitles + BGM)")
    avatar = os.path.join(assets, 'avatar.mp4')
    sub_2k = os.path.join(assets, 'subtitle_2k.ass')
    if os.path.exists(avatar) and os.path.exists(sub_2k):
        run([
            PYTHON, os.path.join('scripts', 'compose_final.py'),
            '--avatar', avatar,
            '--subtitle', sub_2k,
            '--bgm', args.bgm,
            '--output', os.path.join(assets, 'final.mp4'),
            '--ffmpeg', args.ffmpeg,
            '--width', '1440', '--height', '2560',
            '--bgm-volume', '0.70'
        ])
    else:
        print(f"  SKIP: avatar.mp4 or subtitle_2k.ass not found")
        print(f"  Run this step after Steps 4-6 are complete")

    step("Pipeline complete!")
    print(f"  Output: {assets}/final.mp4")
    print(f"\n  Verify:")
    print(f"  {args.ffmpeg} -i {assets}/final.mp4 2>&1 | grep -E 'Duration|Stream'")

if __name__ == '__main__':
    main()
