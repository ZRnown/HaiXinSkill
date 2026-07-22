---
name: tarot-video-pipeline
description: >
  塔罗牌短视频全自动制作流程：源视频下载 → 转录文案 → LLM 改编（中文+印尼语）→
  TTS 语音合成（音色克隆）→ DreamFace 数字人说话视频 → 逐词 ASS 字幕生成 →
  去水印 + 2K 画质升级 + 烧字幕 + BGM 混音 → 最终成片。
  适用于 Facebook/抖音/小红书等平台的塔罗、情感、玄学类竖屏短视频批量生产。
  触发词：塔罗视频, 塔罗短视频, tarot video, 数字人塔罗, 情感短视频, 玄学视频,
  印尼语塔罗, Facebook 塔罗, 做塔罗视频, 批量塔罗视频.
---

# tarot-video-pipeline — 塔罗短视频全自动制作流程

从一条源视频到一条高质量的 2K 数字人塔罗短视频，全流程本地化执行。

## 流程总览

```
源视频(FB/抖音) ──→ ① 下载+转录 ──→ ② LLM改编(中文+印尼语)
                                              │
                                              ▼
③ TTS语音合成 ←── 音色克隆文件(参考MP3)
      │
      ▼
④ DreamFace数字人 ←── 塔罗静止图片(jpg/png)
      │
      ▼
⑤ 逐词ASS字幕生成 ←── 印尼语文案 + 语音时长
      │
      ▼
⑥ 终合成: 去水印 + 2K升级 + 烧字幕 + BGM混音
      │
      ▼
   final.mp4 (1440×2560, H264, 25fps)
```

## 依赖工具

| 工具 | 用途 | 安装/位置 |
|------|------|-----------|
| **ffmpeg** | 视频处理/合成 | `~/.manify/bin/ffmpeg` (自动安装) |
| **yt-dlp** | 视频下载 | `pip install yt-dlp` |
| **faster-whisper** | 语音转文字 | `pip install faster-whisper` |
| **DreamAPI (dream_avatar)** | 数字人生成 | Manyfy 内置工具 |
| **DreamAPI (dream_lipsync)** | 唇形同步(可选) | Manyfy 内置工具 |
| **Python 3.9+** | 脚本运行 | 系统自带 |

## 详细步骤

### Step 1 — 下载源视频 + 提取音频

```bash
# 下载视频 (支持 Facebook/抖音/小红书等)
yt-dlp -o "source.%(ext)s" "https://www.facebook.com/share/v/XXXXX"

# 提取音频 (16kHz mono WAV, 用于 whisper 转录)
~/.manify/bin/ffmpeg -i source.mp4 -vn -acodec pcm_s16le -ar 16000 -ac 1 audio.wav
```

### Step 2 — Whisper 转录 + LLM 改编

#### 2a. 转录源视频

```bash
python3 scripts/transcribe.py audio.wav transcript.json id base
```

- `id` = 印尼语语言代码; `zh` = 中文; `en` = 英语; 不填 = 自动检测
- 输出 `transcript.json` 包含逐词时间戳

#### 2b. LLM 改编文案

读取转录文本，让 LLM 产出两个版本：

1. **中文改编版** (存为 `改编版.txt`)：重新润色，保留原意，增强情感表达
2. **印尼语正式版** (存为 `versi_indonesia.txt`)：修正 ASR 错误，润色语法，适配短视频节奏

改编要点：
- 开头 3 秒必须有钩子（"Ketika tiga kartu terbuka..."）
- 控制在 40-60 秒口播长度（约 120-180 词）
- 结尾加互动引导（"Tulis di kolom komentar..."）
- 保留塔罗牌关键词（Emperor, Queen of Cups, 10 of Pentacles 等）

### Step 3 — TTS 语音合成

使用 DreamAPI voice 克隆音色，从印尼语文案生成语音：

1. 准备音色参考文件（如 `Rizki音色文件.mp3`，28秒清晰人声）
2. 调用 DreamAPI voice clone + TTS：
   - 输入：印尼语文案 + 参考音色 MP3
   - 输出：`voice.wav` (24kHz mono PCM)

技术参数：
- 采样率：24000 Hz
- 声道：mono
- 格式：WAV (PCM 16-bit)
- 时长：40-60 秒（跟随文案长度）

### Step 4 — DreamFace 数字人视频生成

使用 `dream_avatar` 工具生成说话的数字人视频：

```
输入：
  - image: 塔罗静止图片 (jpg/png, 竖屏, 如 1600×2848)
  - audio: voice.wav (Step 3 输出)
  - prompt: 风格描述 (如 "mystical tarot reader, soft lighting, vertical portrait")

输出：
  - avatar.mp4 (约 702×1248, 25fps, H264+AAC)
  - 时长跟随音频
```

**注意**：DreamFace 会在视频右上角添加水印 logo，Step 6 会去除。

### Step 5 — 逐词 ASS 字幕生成

```bash
python3 scripts/gen_ass.py \
  --text versi_indonesia.txt \
  --audio voice.wav \
  --output subtitle.ass \
  --resolution 720 \
  --title "Tarot Subtitle"
```

生成逻辑：
1. 读取印尼语文案，按空格分词
2. 用 ffmpeg 获取 voice.wav 时长
3. 按句子结尾加权（句末词 1.5x 时长）均匀分配时间
4. 输出 ASS 文件，每个词一行 Dialogue，带 `{\fad(80,80)}` 淡入淡出

**字幕样式（已验证）：**

| 参数 | 720p 值 | 2K 值 | 说明 |
|------|---------|-------|------|
| PlayResX | 720 | 1440 | 画布宽度 |
| PlayResY | 1280 | 2560 | 画布高度 |
| Fontname | Helvetica | Helvetica | 无衬线字体 |
| Fontsize | 52 | 44 | 字号 |
| PrimaryColour | &H00FFFFFF | &H00FFFFFF | 白色 |
| Italic | 1 | 1 | 斜体 |
| Outline | 1.5 | 1.5 | 描边 |
| Shadow | 2 | 2 | 阴影 |
| Alignment | 2 | 2 | 底部居中 |
| MarginV | 80 | 70 | 底部边距 |
| MarginL/R | 20 | 40 | 左右边距 |
| WrapStyle | 2 | 0 | 换行模式 |

### Step 6 — 终合成：去水印 + 2K + 烧字幕 + BGM

```bash
python3 scripts/compose_final.py \
  --avatar avatar.mp4 \
  --subtitle subtitle_2k.ass \
  --bgm mystical_piano.mp3 \
  --output final.mp4 \
  --width 1440 \
  --height 2560 \
  --bgm-volume 0.70
```

#### 6a. 水印去除

DreamFace 在 avatar.mp4 右上角添加 logo 水印。去除方法：

**方法一（推荐）：裁剪 + 填充**
```bash
# 裁掉顶部水印区域，再用黑色填充回去
crop=ih:iw:0:0,  # 保持画面不变
# 或直接覆盖水印区域为黑色矩形
drawbox=x=W-w:y=0:w=LOGO_W:h=LOGO_H:color=black:t=fill
```

**方法二：delogo 滤镜**
```bash
# 需要准备水印区域的 mask PNG
delogo=x=X:y=Y:w=W:h=H:file=mask.png
```

#### 6b. 2K 画质升级

```
scale=1440:2560:force_original_aspect_ratio=decrease,
pad=1440:2560:(ow-iw)/2:(oh-ih)/2,
unsharp=5:5:0.8:3:3:0.4
```

- `lanczos` 插值（scale 默认）实现 702×1248 → 1440×2560 放大
- `unsharp` 锐化补偿插值带来的模糊

#### 6c. 烧字幕

```
subtitles=subtitle_2k.ass
```

- ASS 文件的 PlayResX/Y 必须与输出分辨率匹配（1440×2560）
- macOS 字体路径：`/System/Library/Fonts`

#### 6d. BGM 混音

```
[1:a]atrim=duration=DURATION,
     afade=t=in:st=0:d=2,
     afade=t=out:st=DURATION-5:d=5,
     volume=0.70[bgm];
[0:a][bgm]amix=inputs=2:duration=first:normalize=0[a]
```

- BGM 音量 0.70（语音音量 1.0 不变）
- 开头 2 秒淡入，结尾 5 秒淡出
- `normalize=0` 防止 amix 自动降低音量

#### 6e. 编码参数

| 参数 | 值 | 说明 |
|------|-----|------|
| codec | libx264 | H264 编码 |
| preset | fast | 速度/质量平衡 |
| crf | 23 | 质量（18=最高, 28=最低） |
| pix_fmt | yuv420p | 兼容性 |
| audio | aac 128k | AAC 编码 |

## 验证清单

合成完成后检查：

```bash
FF=~/.manify/bin/ffmpeg

# 1. 文件存在 + 时长正确
$FF -i final.mp4 2>&1 | grep Duration

# 2. 分辨率 = 1440x2560
$FF -i final.mp4 2>&1 | grep "Stream.*Video"

# 3. 有音频流
$FF -i final.mp4 2>&1 | grep "Stream.*Audio"

# 4. 截图验证字幕位置 + 水印去除
$FF -i final.mp4 -ss 10 -frames:v 1 check.png
```

## 文件夹结构（每个视频项目）

```
7.23/
├── 7.23.mp4                  # 源视频
├── 7.23.txt                  # 原始转录
├── 7.23改编版.txt             # 中文改编
├── 7.23_versi_indonesia.txt  # 印尼语正式版
├── 文案.txt                   # 源视频信息+链接
├── script_short.txt          # TTS 输入文本（精简版）
└── assets/
    ├── tarot_img.jpeg        # 塔罗静止图片
    ├── voice.wav             # TTS 语音
    ├── avatar.mp4            # DreamFace 数字人视频
    ├── subtitle.ass          # 720p 字幕
    ├── subtitle_2k.ass       # 2K 字幕
    └── final.mp4             # 最终成片
```

## 批量处理

多个视频可批量执行，每个视频独立文件夹，脚本自动遍历：

```bash
python3 scripts/compose_final.py --batch --input-dir fb_videos/ --dates 7.23,7.24,7.26,7.27,7.28
```

## 注意事项

1. **DreamFace 水印**：avatar.mp4 右上角有 DreamFace logo，必须去除
2. **字幕分辨率匹配**：ASS 的 PlayResX/Y 必须等于输出分辨率，否则字幕位置偏移
3. **BGM 音量**：0.70 是验证过的最佳值，低于 0.5 听不清，高于 0.8 盖过人声
4. **2K 是插值放大**：源视频 702×1248 放大到 1440×2560，画面更平滑但不会凭空增加细节
5. **音色克隆**：参考音频需 10 秒以上清晰人声，同一音色可复用
6. **文案长度**：控制在 40-60 秒，太短信息量不够，太长完播率下降
