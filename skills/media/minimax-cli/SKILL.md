---
name: minimax-cli
description: "MiniMax Cloud CLI (mmx-cli): text, image, video, speech, music generation via MiniMax API."
version: 1.0.0
metadata:
  hermes:
    tags: [minimax, mmx, cli, music, video, image, speech, tts]
    related_skills: [heartmula]
---

# MiniMax CLI (mmx-cli) — Cloud Music & Media Generation

## Overview

`mmx-cli` is MiniMax's official cloud CLI for AI generation: text, images, video, speech (TTS), and music. Distinct from `heartmula` (open-source local model) — this is a cloud API client requiring a MiniMax API key and Token Plan subscription.

**Requires**: Node.js 18+, MiniMax API key (Token Plan)

## Installation

```bash
npm install -g mmx-cli
```

## Authentication

```bash
mmx auth login --api-key sk-cp-xxxxx
```

Key is saved to `~/.mmx/config.json` (WSL: `/root/.mmx/config.json`).

## Check Quota

```bash
mmx quota
mmx quota show   # detailed JSON
```

## Core Commands

### Text Chat
```bash
mmx text chat --message "Hello" --model MiniMax-M2.7
mmx text chat --model MiniMax-M2.7-highspeed --message "Hello" --stream
mmx text chat --system "You are a helpful assistant" --message "Write a poem"
```

### Image Generation
```bash
mmx image "A cat in a spacesuit"
mmx image generate --prompt "A cat" --n 3 --aspect-ratio 16:9
mmx image generate --prompt "Logo" --out-dir ./out/
```

**Critical pitfall — `--out` does NOT reliably redirect output files.** The CLI always writes to `image_001.jpg` (or `image_002.jpg`, etc.) in the **current working directory**, regardless of `--out`. The output JSON says "saved" with the requested path, but the file actually lands in CWD. Workaround:
```bash
cd /target/directory
mmx image "prompt" --aspect-ratio 16:9          # generates image_001.jpg
mv image_001.jpg desired_name.jpg               # immediately rename
```

### Video Generation
```bash
mmx video generate --prompt "Ocean waves at sunset" --async
mmx video generate --prompt "A robot painting" --download robot.mp4
mmx video task get --task-id <id>
mmx video download --file-id <id> --out video.mp4
```

> ⚠️ **Video requires Max plan or above** — Hailuo-2.3 / Hailuo-2.3-Fast models are NOT available on standard/free tiers. Check `mmx quota show` for `MiniMax-Hailuo-*` entitlements.

### Speech / TTS
```bash
mmx speech synthesize --text "Hello!" --out hello.mp3
mmx speech synthesize --text "Stream me" --stream | mpv -
mmx speech synthesize --text "Hi" --voice English_magnetic_voiced_man --speed 1.2
mmx voices   # list available voices
```

### Music Generation
```bash
mmx music generate --prompt "Upbeat pop" --lyrics "[verse] La da dee..." --style "light jazz"
```

**Music generation example:**
```bash
mmx music generate \
  --prompt "轻快爵士风格，夏天的海边，阳光沙滩" \
  --lyrics "[verse]
海风吹过金色的沙滩
阳光洒在蔚蓝的海面
夏日的微风轻轻吹过
带走所有的忧愁" \
  --style "light jazz, upbeat, summer vibes"
```

Output file path: printed in output (e.g., `music_2026-05-07-23-35-37.mp3`).

**Finding newly generated files when many exist**: The agent's working directory accumulates prior session outputs. Use `ls -lt` (sort by modification time, newest first) to identify just-generated files, then filter by today's date or a known time window:

```bash
ls -lt /root/.hermes/hermes-agent/music_2026-05-10*.mp3
# or for any date
ls -lt /root/.hermes/hermes-agent/music_$(date +%Y-%m-%d)*.mp3
```

**Pitfall**: `find /root -name "music*.mp3"` returns all历史 files — you must sort/time-filter to identify the freshly generated ones.

### Vision
```bash
mmx vision photo.jpg
```

### Search
```bash
mmx search "MiniMax AI latest news"
```

## File Output Location

**Critical WSL note**: `mmx-cli` saves files to the **current working directory** at the time of command execution, NOT to `/root/` and NOT to `--out-dir` (that flag does not reliably redirect output). When running in the Hermes agent environment:

- Default working directory: `/root/.hermes/hermes-agent/`
- Generated files appear at `/root/.hermes/hermes-agent/music_2026-05-07-23-35-37.mp3`
- Always `cd` to the desired output directory before running the command, then copy the result elsewhere afterward

## Copying to Windows Desktop (WSL)

```bash
# Find Windows username
ls /mnt/c/Users/

# Copy to desktop
cp /path/to/file.mp3 /mnt/c/Users/<Username>/Desktop/<filename>.mp3
```

Example:
```bash
cp /root/.hermes/hermes-agent/music_2026-05-07-23-35-37.mp3 /mnt/c/Users/Administrator/Desktop/夏日海边轻快爵士.mp3
```

## Model Support by Plan

| Feature | Required Plan |
|---------|---------------|
| Text (MiniMax-M2.7) | Standard |
| Text (MiniMax-M2.7-highspeed) | Higher tier |
| Image (image-01) | Standard |
| Video (Hailuo-2.3) | **Max plan required** |
| Music (music-2.6) | Standard |
| Speech (speech-hd) | Standard |

## Links
- Repo: https://github.com/MiniMax-AI/cli
- NPM: https://www.npmjs.com/package/mmx-cli
- Global Platform: https://platform.minimax.io
- CN Platform: https://platform.minimaxi.com

## Batch Image Generation Patterns

For multi-image batch generation (e.g., illustrating a poem line-by-line), see `references/batch-generation.md` — covers the `--out` redirection bug, Python loop pattern, naming strategy, and video polling.

## Batch Music Generation (Poetry → Song)

For generating songs from Chinese poetry at scale (e.g., Li Bai poem collection → 周杰伦风格 songs), see `references/batch-music-generation.md` — covers the music `--output` flag quirk, sequential generation loop, style prompt reference by poem mood, and WSL path mapping.
