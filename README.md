# HaiXinSkill — 短视频字幕工作流技能集

一套从「下载社媒视频 → 转录文案 → 生成字幕视频」的完整工作流技能集合。

## 包含技能

### 1. video-transcribe — 视频转录
- 用 yt-dlp 从 YouTube / TikTok / Bilibili 等平台下载视频音频
- ffmpeg 提取 16kHz mono WAV
- faster-whisper（medium 模型, CPU int8）本地转录，无需 API key
- 输出带 word-level 时间戳的 JSON + SRT
- 详见 `video-transcribe/SKILL.md`

### 2. tiktok-caption-template — TikTok 双语字幕模板
- 基于 Remotion 的 1080x1920 竖屏 60fps 字幕视频模板
- 引子段：英文逐词高亮（绿色当前词 + 放大，白色黑描边待播词）
- 短语段：双语圆角胶囊（西语黄色+黑描边 / 英语黑色，白色圆角背景，弹簧入场）
- 详见 `tiktok-caption-template/SKILL.md`

## 工作流

```
社媒视频 URL/文件
       │
       ▼
  video-transcribe  ──→  带时间戳的 JSON
       │
       ▼
  tiktok-caption-template  ──→  带字幕的竖屏 MP4
```

1. 用 `video-transcribe` 下载视频并转录，得到 `Caption[]` 格式的 JSON
2. 把 JSON 和视频文件放入 `tiktok-caption-template/public/`
3. 修改 `index.tsx` 中的字幕文件路径、`PHRASE_DATA`、引子/短语分界帧
4. 渲染输出竖屏字幕视频
