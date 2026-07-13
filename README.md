# HaiXinSkill — 短视频创作工作流技能集

一套从「下载社媒视频 → 转录文案 → 剪辑/调色/渲染 → 生成字幕视频」的完整工作流技能集合。

## 包含技能

### 1. video-transcribe — 视频转录
- 用 yt-dlp 从 YouTube / TikTok / Bilibili 等平台下载视频音频
- ffmpeg 提取 16kHz mono WAV
- faster-whisper（medium 模型, CPU int8）本地转录，无需 API key
- 输出带 word-level 时间戳的 JSON + SRT
- 详见 `video-transcribe/SKILL.md`

### 2. video-use — 对话式视频剪辑
- 基于原始 transcript + 按需可视化，用对话方式剪辑任意视频
- 转录（faster-whisper 本地，无需 API key）→ 裁剪 → 调色 → 生成叠加动画 → 烧录字幕
- helpers/ 包含全部编辑脚本：transcribe / transcribe_batch / pack_transcripts / render / grade / timeline_view
- 支持口播、混剪、教程、旅拍、访谈等多种场景
- 详见 `video-use/SKILL.md`

### 3. tiktok-caption-template — TikTok 双语字幕模板
- 基于 Remotion 的 1080x1920 竖屏 60fps 字幕视频模板
- 引子段：英文逐词高亮（绿色当前词 + 放大，白色黑描边待播词）
- 短语段：双语圆角胶囊（西语黄色+黑描边 / 英语黑色，白色圆角背景，弹簧入场）
- 详见 `tiktok-caption-template/SKILL.md`

## 工作流

```
社媒视频 URL/文件
       │
       ▼
  video-transcribe  ──→  带时间戳的 JSON / SRT
       │
       ▼
  video-use  ──→  剪辑 / 调色 / 渲染成品视频
       │           （转录 → 裁剪 → 调色 → 动画 → 烧录字幕）
       ▼
  tiktok-caption-template  ──→  带双语字幕的竖屏 MP4
```

1. 用 `video-transcribe` 下载视频并转录，得到 `Caption[]` 格式的 JSON
2. 用 `video-use` 对话式剪辑：转录 → 裁剪 → 调色 → 生成动画 → 渲染输出
3. 如需双语字幕，把 JSON 和视频文件放入 `tiktok-caption-template/public/`
4. 修改 `index.tsx` 中的字幕文件路径、`PHRASE_DATA`、引子/短语分界帧
5. 渲染输出竖屏字幕视频
