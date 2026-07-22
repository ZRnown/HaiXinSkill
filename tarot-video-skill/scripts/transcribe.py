#!/usr/bin/env python3
"""Transcribe audio to word-level JSON using faster-whisper.

Usage:
  python3 transcribe.py audio.wav output.json id base

  id   = language code (id=印尼语, zh=中文, en=英语, ""=auto)
  base = model size (tiny/base/small/medium/large-v3)
"""
import sys, json

try:
    from faster_whisper import WhisperModel
except ImportError:
    print("Install: pip install faster-whisper")
    sys.exit(1)

def transcribe(audio_path, output_path, language="", model_size="base"):
    model = WhisperModel(model_size, device="cpu", compute_type="int8")
    segments, info = model.transcribe(
        audio_path,
        language=language if language else None,
        word_timestamps=True,
        vad_filter=True
    )

    result = {
        "language": info.language,
        "duration": info.duration,
        "text": "",
        "words": [],
        "segments": []
    }

    for seg in segments:
        result["text"] += seg.text + " "
        seg_data = {
            "start": seg.start,
            "end": seg.end,
            "text": seg.text.strip()
        }
        if seg.words:
            seg_data["words"] = [
                {"word": w.word, "start": w.start, "end": w.end,
                 "probability": w.probability}
                for w in seg.words
            ]
            result["words"].extend(seg_data["words"])
        result["segments"].append(seg_data)

    result["text"] = result["text"].strip()

    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(result, f, ensure_ascii=False, indent=2)

    print(f"Language: {result['language']} | Duration: {result['duration']:.1f}s")
    print(f"Words: {len(result['words'])} | Segments: {len(result['segments'])}")
    print(f"-> {output_path}")
    print(f"\nText preview:\n{result['text'][:500]}...")

if __name__ == '__main__':
    audio = sys.argv[1]
    output = sys.argv[2] if len(sys.argv) > 2 else "transcript.json"
    lang = sys.argv[3] if len(sys.argv) > 3 else ""
    model = sys.argv[4] if len(sys.argv) > 4 else "base"
    transcribe(audio, output, lang, model)
