#!/usr/bin/env python3
"""Download video from Facebook/TikTok/Douyin/Xiaohongshu + extract audio.

Requires yt-dlp: pip install yt-dlp

Usage:
  python3 download_source.py "https://www.facebook.com/share/v/XXXXX" --output source.mp4
  python3 download_source.py "URL" --output source.mp4 --extract-audio
"""
import sys, os, subprocess, argparse

def download(url, output_path, ffmpeg_path="ffmpeg"):
    """Download video using yt-dlp."""
    cmd = [
        sys.executable, "-m", "yt_dlp",
        "-o", output_path,
        "--ffmpeg-location", os.path.dirname(ffmpeg_path) or ".",
        url
    ]
    print(f"Downloading: {url}")
    r = subprocess.run(cmd)
    if r.returncode != 0:
        print(f"Download failed (exit {r.returncode})")
        return False
    print(f"Saved: {output_path}")
    return True


def extract_audio(video_path, audio_path, ffmpeg_path="ffmpeg"):
    """Extract audio as 16kHz mono WAV for whisper transcription."""
    cmd = [
        ffmpeg_path, '-y',
        '-i', video_path,
        '-vn', '-acodec', 'pcm_s16le',
        '-ar', '16000', '-ac', '1',
        audio_path
    ]
    print(f"Extracting audio: {video_path} -> {audio_path}")
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode == 0:
        print(f"Saved: {audio_path}")
        return True
    else:
        print(f"Failed: {r.stderr[-200:]}")
        return False


def main():
    parser = argparse.ArgumentParser(
        description="Download video + extract audio"
    )
    parser.add_argument('url', help='Video URL')
    parser.add_argument('--output', '-o', default='source.mp4',
                        help='Output video path')
    parser.add_argument('--extract-audio', action='store_true',
                        help='Also extract 16kHz mono WAV')
    parser.add_argument('--audio-output', default='audio.wav',
                        help='Audio output path')
    parser.add_argument('--ffmpeg', default='ffmpeg')

    args = parser.parse_args()

    if download(args.url, args.output, args.ffmpeg):
        if args.extract_audio:
            extract_audio(args.output, args.audio_output, args.ffmpeg)


if __name__ == '__main__':
    main()
