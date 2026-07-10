---
name: video-transcribe
description: >
  Transcribe a video or audio file to timed text using faster-whisper (local, no API key needed).
  Accepts a local file path OR a URL (YouTube, TikTok, Bilibili, etc.) — yt-dlp fetches the audio
  automatically. Outputs segment-level JSON with start/end timestamps and detected language.
  Use when the user wants to: 转录视频, 语音转文字, 提取字幕, transcribe a video/audio, get a
  transcript with timestamps, "把视频里的语音转成文字", or gives a video URL and wants the text.
  Supports auto language detection or a forced language hint. Model sizes: tiny/base/small/medium/large.
---

# video-transcribe — local speech-to-text with faster-whisper

Transcribe any video or audio to timed text — fully local, no API key, no cloud calls.
Powered by `faster-whisper` (CTranslate2 backend) + `yt-dlp` for URL sources.

## Prerequisites

- **Python** at `C:\Users\admin\AppData\Local\Programs\Python\Python312\python.exe`
- **faster-whisper** installed (`pip install faster-whisper`)
- **yt-dlp** installed (`pip install yt-dlp`) — only needed for URL sources
- **ffmpeg** available (for audio extraction from video files)
- **Proxy** `http://127.0.0.1:7897` — set `HTTP_PROXY` / `HTTPS_PROXY` for yt-dlp downloads and
  HuggingFace model downloads

## Workflow

### Step 1 — Get the audio

**If the input is a URL** (YouTube, TikTok, Bilibili, etc.):

```bash
set HTTP_PROXY=http://127.0.0.1:7897
set HTTPS_PROXY=http://127.0.0.1:7897
yt-dlp --cache-dir .cache/yt-dlp -x --audio-format wav --audio-quality 0 \
  -o "audio.%(ext)s" "<URL>"
```

- `--audio-quality 0` = best quality
- If yt-dlp fails with extraction errors, run `yt-dlp -U` (self-update) and retry once
- For TikTok specifically: yt-dlp works without login for public videos
- If the URL is a local file path, skip this step — go straight to Step 2

**If the input is a local video file**, extract audio with ffmpeg:

```bash
ffmpeg -i "<video_path>" -vn -acodec pcm_s16le -ar 16000 -ac 1 audio.wav
```

- `-ar 16000 -ac 1`: 16kHz mono — optimal for Whisper, reduces file size
- Use the ffmpeg with libass at `C:\Users\admin\.manify\workspace\.runs\a350d84dca2e\node_modules\ffmpeg-static\ffmpeg.exe`
  or the JianyingPro ffmpeg at `C:\Users\admin\AppData\Local\JianyingPro\Apps\10.9.0.14199\ffmpeg.exe`

### Step 2 — Transcribe with faster-whisper

Run the Python transcription script. The key parameters:

```python
from faster_whisper import WhisperModel

model = WhisperModel("medium", device="cpu", compute_type="int8")  # or "cuda" if GPU available
segments, info = model.transcribe(
    "audio.wav",
    language=None,        # None = auto-detect; or "en", "es", "zh", etc.
    beam_size=5,
    word_timestamps=True,  # word-level timestamps for precise subtitle alignment
)
```

**Model sizes** (trade-off between speed and accuracy):
| Size | VRAM/RAM | Speed | Accuracy |
|------|----------|-------|----------|
| tiny | ~1 GB | Fastest | Basic |
| base | ~1 GB | Very fast | OK |
| small | ~2 GB | Fast | Good |
| medium | ~5 GB | Medium | Very good (recommended default) |
| large | ~10 GB | Slow | Best |

- Models are cached at `C:\Users\admin\.cache\huggingface\hub\models--Systran--faster-whisper-<size>`
- First run downloads the model (~1-3 GB); subsequent runs use the cache
- `device="cpu"` works everywhere; `device="cuda"` if NVIDIA GPU available (much faster)
- `compute_type="int8"` for CPU; `compute_type="float16"` for GPU

### Step 3 — Output the transcript

Collect segments into a structured JSON:

```json
{
  "language": "en",
  "language_probability": 0.99,
  "duration": 15.5,
  "segments": [
    {
      "start": 0.0,
      "end": 3.2,
      "text": "I'm your teacher for today.",
      "words": [
        {"word": "I'm", "start": 0.0, "end": 0.4, "probability": 0.95},
        ...
      ]
    }
  ]
}
```

Save as `transcript.json` in the run directory. For the user-facing deliverable, also write a
readable `.txt` or `.srt` if the user wants subtitles.

### SRT format (optional)

If the user wants a subtitle file:

```
1
00:00:00,000 --> 00:00:03,200
I'm your teacher for today.
```

## Environment notes (this machine)

- **Encoding**: Always run Python with `-X utf8` flag or set `PYTHONIOENCODING=utf-8` to avoid
  GBK codec errors on Windows when output contains emoji or non-ASCII text
- **Proxy**: yt-dlp and HuggingFace model downloads need `HTTP_PROXY=http://127.0.0.1:7897`
- **No WSL**: bash is not available; use `cmd /c` for shell commands
- **faster-whisper**: already installed; medium model cached locally

## When it fails

- **SSL errors downloading model** — set proxy env vars before importing faster_whisper
- **yt-dlp extraction error** — run `yt-dlp -U` to self-update, retry once
- **TikTok age/login gate** — public TikTok videos work without login; private/age-restricted ones
  don't; tell the user what's blocking it
- **GPU OOM** — fall back to `device="cpu", compute_type="int8"`, or use a smaller model
- **Wrong language detected** — pass `language="xx"` explicitly to force detection
