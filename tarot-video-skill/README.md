# tarot-video-skill

塔罗牌短视频全自动制作流程技能包。从源视频下载到 2K 数字人成片，全流程本地化执行。

## 流程

```
源视频(FB/抖音) → ① 下载+转录 → ② LLM改编(中文+印尼语) → ③ TTS语音合成(音色克隆)
→ ④ DreamFace数字人 → ⑤ 逐词ASS字幕 → ⑥ 去水印+2K+烧字幕+BGM → final.mp4
```

## 快速开始

```bash
# 一键运行完整流水线（自动步骤 + 手动步骤提示）
python3 scripts/run_pipeline.py \
  --date 7.30 \
  --url "https://www.facebook.com/share/v/XXXXX" \
  --voice path/to/voice_reference.mp3 \
  --image path/to/tarot_image.jpg
```

或分步执行：

```bash
# Step 1: 下载视频 + 提取音频
python3 scripts/download_source.py "URL" -o source.mp4 --extract-audio

# Step 2: Whisper 转录
python3 scripts/transcribe.py audio.wav transcript.json id base

# Step 3-5: LLM改编 / TTS / DreamFace（使用 Manyfy agent 工具）
#   - dream_avatar: 图片+音频 → 数字人视频
#   - voice clone: 参考音色+文本 → TTS语音

# Step 6: 生成字幕
python3 scripts/gen_ass.py --text script.txt --audio voice.wav --output subtitle.ass
python3 scripts/gen_ass.py --text script.txt --audio voice.wav --output subtitle_2k.ass --res 1440

# Step 7: 终合成
python3 scripts/compose_final.py \
  --avatar avatar.mp4 \
  --subtitle subtitle_2k.ass \
  --bgm mystical_piano.mp3 \
  --output final.mp4
```

## 批量处理

```bash
# 批量生成字幕
python3 scripts/gen_ass.py --batch --base-dir fb_videos --dates 7.23,7.24,7.26,7.27,7.28

# 批量终合成
python3 scripts/compose_final.py \
  --batch --base-dir fb_videos --dates 7.23,7.24,7.26,7.27,7.28 \
  --bgm-file material/mystical_piano.mp3
```

## 文件结构

```
tarot-video-skill/
├── SKILL.md                          # 完整技能文档（流程+参数+验证清单）
├── README.md                         # 本文件
├── requirements.txt                  # Python 依赖
├── scripts/
│   ├── run_pipeline.py               # 端到端流水线运行器
│   ├── download_source.py            # Step 1: 视频下载+音频提取
│   ├── transcribe.py                 # Step 2: Whisper 转录
│   ├── gen_ass.py                    # Step 6: 逐词 ASS 字幕生成
│   └── compose_final.py              # Step 7: 去水印+2K+字幕+BGM 终合成
└── templates/
    ├── subtitle_720p_template.ass    # 720p 字幕模板
    └── subtitle_2k_template.ass      # 2K 字幕模板
```

## 技术参数（已验证）

| 参数 | 值 |
|------|-----|
| 输出分辨率 | 1440×2560 (2K 竖屏) |
| 帧率 | 25 fps |
| 视频编码 | H264 (libx264, preset=fast, crf=23) |
| 音频编码 | AAC 128k |
| 字幕字体 | Helvetica, 斜体, 白色+黑色描边 |
| BGM 音量 | 0.70 (语音 1.0) |
| BGM 淡入/淡出 | 2s / 5s |
| 2K 插值 | lanczos + unsharp 锐化 |
| 字幕淡入/淡出 | 80ms / 80ms |

## 依赖安装

```bash
pip install -r requirements.txt

# ffmpeg (Manyfy 自带)
# 路径: ~/.manify/bin/ffmpeg
```

## 验证清单

```bash
FF=~/.manify/bin/ffmpeg

# 1. 时长
$FF -i final.mp4 2>&1 | grep Duration

# 2. 分辨率 = 1440x2560
$FF -i final.mp4 2>&1 | grep "Stream.*Video"

# 3. 有音频流
$FF -i final.mp4 2>&1 | grep "Stream.*Audio"

# 4. 截图验证字幕 + 水印去除
$FF -i final.mp4 -ss 10 -frames:v 1 check.png
```
