"""Transcribe a video with faster-whisper (local, no API key).

Drop-in replacement for the original ElevenLabs Scribe transcribe.py.
Extracts mono 16kHz audio via ffmpeg, runs faster-whisper locally with
word-level timestamps, and writes JSON in the SAME schema as ElevenLabs
Scribe so that transcribe_batch.py, pack_transcripts.py, render.py, and
timeline_view.py all work without modification.

Output JSON schema (ElevenLabs Scribe compatible):
    {
        "language_code": "en",
        "words": [
            {"type": "word", "text": "Hello", "start": 0.0, "end": 0.5, "speaker_id": "0"},
            {"type": "spacing", "text": " ", "start": 0.5, "end": 0.5, "speaker_id": "0"},
            ...
        ]
    }

Note: faster-whisper does NOT provide speaker diarization or audio-event
tagging. speaker_id is always "0" and no audio_event entries are emitted.
These limitations are acceptable for most talking-head / tutorial content.

Usage:
    python helpers/transcribe.py <video_path>
    python helpers/transcribe.py <video_path> --edit-dir /custom/edit
    python helpers/transcribe.py <video_path> --language en
    python helpers/transcribe.py <video_path> --model medium
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import tempfile
import time
from pathlib import Path

# faster-whisper is a local dependency (no API key needed)
try:
    from faster_whisper import WhisperModel
except ImportError:
    sys.exit(
        "faster_whisper is not installed. Install with: pip install faster-whisper"
    )


# Model size: tiny < base < small < medium < large-v3
# medium is the default — good accuracy/speed balance on CPU (int8 quantized)
DEFAULT_MODEL = "medium"


# --------------------------------------------------------------------------- #
# Audio extraction (identical to original — ffmpeg mono 16kHz WAV)
# --------------------------------------------------------------------------- #
def extract_audio(video_path: Path, dest: Path) -> None:
    cmd = [
        "ffmpeg", "-y", "-i", str(video_path),
        "-vn", "-ac", "1", "-ar", "16000", "-c:a", "pcm_s16le",
        str(dest),
    ]
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


# --------------------------------------------------------------------------- #
# Local transcription with faster-whisper
# --------------------------------------------------------------------------- #
# Cache loaded models so batch transcription doesn't reload on every file.
_model_cache: dict[str, WhisperModel] = {}


def get_model(model_size: str) -> WhisperModel:
    if model_size not in _model_cache:
        if model_size not in _model_cache:
            print(f"  loading faster-whisper model '{model_size}' (CPU int8)...", flush=True)
        _model_cache[model_size] = WhisperModel(
            model_size,
            device="cpu",
            compute_type="int8",
        )
    return _model_cache[model_size]


def transcribe_local(
    audio_path: Path,
    language: str | None = None,
    model_size: str = DEFAULT_MODEL,
) -> dict:
    """Run faster-whisper on a WAV file and return Scribe-compatible JSON."""
    model = get_model(model_size)

    segments, info = model.transcribe(
        str(audio_path),
        language=language,            # None = auto-detect
        word_timestamps=True,
        vad_filter=True,              # skip silence, improves quality
        beam_size=5,
    )

    words: list[dict] = []

    for segment in segments:
        if segment.words:
            for word in segment.words:
                # faster-whisper word objects have: word, start, end, probability
                w_text = word.word.strip()
                if not w_text:
                    continue

                # Emit the word
                words.append({
                    "type": "word",
                    "text": w_text,
                    "start": round(word.start, 3),
                    "end": round(word.end, 3),
                    "speaker_id": "0",  # no diarization
                })

                # Emit a spacing token after each word (Scribe schema)
                words.append({
                    "type": "spacing",
                    "text": " ",
                    "start": round(word.end, 3),
                    "end": round(word.end, 3),
                    "speaker_id": "0",
                })

    return {
        "language_code": info.language,
        "words": words,
    }


# --------------------------------------------------------------------------- #
# Public API (same signature as the original transcribe_one)
# --------------------------------------------------------------------------- #
def load_api_key() -> str:
    """No-op for compatibility. faster-whisper needs no API key.

    transcribe_batch.py calls load_api_key() and passes the result to
    transcribe_one(). We return an empty string so the call chain works
    without modification.
    """
    return ""


def transcribe_one(
    video: Path,
    edit_dir: Path,
    api_key: str = "",            # ignored — kept for signature compatibility
    language: str | None = None,
    num_speakers: int | None = None,  # ignored — no diarization
    verbose: bool = True,
    model_size: str = DEFAULT_MODEL,
) -> Path:
    """Transcribe a single video. Returns path to transcript JSON.

    Cached: returns existing path immediately if the transcript already exists.
    """
    transcripts_dir = edit_dir / "transcripts"
    transcripts_dir.mkdir(parents=True, exist_ok=True)
    out_path = transcripts_dir / f"{video.stem}.json"

    if out_path.exists():
        if verbose:
            print(f"cached: {out_path.name}")
        return out_path

    if verbose:
        print(f"  extracting audio from {video.name}", flush=True)

    t0 = time.time()
    with tempfile.TemporaryDirectory() as tmp:
        audio = Path(tmp) / f"{video.stem}.wav"
        extract_audio(video, audio)
        size_mb = audio.stat().st_size / (1024 * 1024)
        if verbose:
            print(f"  transcribing {video.stem}.wav ({size_mb:.1f} MB) locally", flush=True)
        payload = transcribe_local(audio, language, model_size)

    out_path.write_text(json.dumps(payload, indent=2))
    dt = time.time() - t0

    if verbose:
        kb = out_path.stat().st_size / 1024
        print(f"  saved: {out_path.name} ({kb:.1f} KB) in {dt:.1f}s")
        if isinstance(payload, dict) and "words" in payload:
            print(f"    words: {len(payload['words'])}")
            print(f"    language: {payload.get('language_code', '?')}")

    return out_path


# --------------------------------------------------------------------------- #
# CLI
# --------------------------------------------------------------------------- #
def main() -> None:
    ap = argparse.ArgumentParser(description="Transcribe a video locally with faster-whisper")
    ap.add_argument("video", type=Path, help="Path to video file")
    ap.add_argument(
        "--edit-dir",
        type=Path,
        default=None,
        help="Edit output directory (default: <video_parent>/edit)",
    )
    ap.add_argument(
        "--language",
        type=str,
        default=None,
        help="Optional ISO language code (e.g., 'en', 'zh'). Omit to auto-detect.",
    )
    ap.add_argument(
        "--model",
        type=str,
        default=DEFAULT_MODEL,
        help=f"Whisper model size: tiny, base, small, medium, large-v3 (default: {DEFAULT_MODEL})",
    )
    # Kept for CLI compatibility with the original, but has no effect
    ap.add_argument(
        "--num-speakers",
        type=int,
        default=None,
        help="(ignored — faster-whisper has no diarization)",
    )
    args = ap.parse_args()

    video = args.video.resolve()
    if not video.exists():
        sys.exit(f"video not found: {video}")

    edit_dir = (args.edit_dir or (video.parent / "edit")).resolve()

    transcribe_one(
        video=video,
        edit_dir=edit_dir,
        language=args.language,
        model_size=args.model,
    )


if __name__ == "__main__":
    main()
