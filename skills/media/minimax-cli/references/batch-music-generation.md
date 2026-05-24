# mmx-cli Batch Music Generation Reference

## Single-song pattern (music generation is sequential/blocking)

```bash
cd /root/.hermes/hermes-agent
mmx music generate \
  --title "静夜思" \
  --lyrics "床前明月光，疑是地上霜。举头望明月，低头思故乡。" \
  --style "周杰伦风格，中国风，R&B节奏，钢琴前奏，方文山词风" \
  --prompt "周杰伦中国风R&B，钢琴前奏，旋律优美，融合古典与流行" \
  --output /mnt/d/李白诗集_周杰伦风格/静夜思_周杰伦风格.mp3

# Move from CWD timestamped name to target location
mv /root/.hermes/hermes-agent/music_YYYY-MM-DD-HH-MM-SS.mp3 /target/path/
```

**Key finding (verified 2026-05-16)**: Unlike images, music generation does respect `--output` in the JSON response, but the CLI still writes a timestamped file to CWD. After each song, the timestamped file must be moved to the target directory — otherwise the next generation creates a new timestamped file in CWD, leaving the old one orphaned.

## Batch loop for poetry → song collection

```bash
mkdir -p /mnt/d/李白诗集_周杰伦风格

mmx music generate --title "蜀道难" \
  --lyrics "噫吁嚱，危乎高哉！蜀道之难，难于上青天！..." \
  --style "周杰伦风格，中国风，R&B节奏，钢琴前奏，方文山词风" \
  --prompt "周杰伦中国风R&B，钢琴前奏，旋律优美，融合古典与流行，豪放激昂" \
  --output /mnt/d/李白诗集_周杰伦风格/蜀道难_周杰伦风格.mp3
mv /root/.hermes/hermes-agent/music_YYYY-MM-DD-HH-MM-SS.mp3 /mnt/d/李白诗集_周杰伦风格/

# Repeat for each poem (run sequentially — music generation is blocking)
```

**Verification after batch:**
```bash
ls -lh /mnt/d/李白诗集_周杰伦风格/
```

## Style prompt reference for Chinese poetry → song

| 诗歌情绪 | 推荐 style 关键词 | 推荐 prompt 关键词 |
|----------|-------------------|-------------------|
| 豪放激昂（将进酒、蜀道难） | 周杰伦风格，中国风，R&B节奏，钢琴前奏，方文山词风 | 豪放激昂 |
| 优美流畅（静夜思、望庐山瀑布） | 周杰伦风格，中国风，R&B节奏，钢琴前奏，方文山词风 | 旋律优美，融合古典与流行 |
| 轻快活泼（早发白帝城） | 周杰伦风格，中国风，R&B节奏，钢琴前奏，方文山词风 | 轻快活泼 |
| 离愁别绪（黄鹤楼送孟浩然） | 周杰伦风格，中国风，R&B节奏，钢琴前奏，方文山词风 | 略带离愁 |
| 空灵惆怅（月下独酌、春夜洛城闻笛） | 周杰伦风格，中国风，R&B节奏，钢琴前奏，方文山词风 | 空灵静谧，惆怅 |
| 先抑后扬（行路难） | 周杰伦风格，中国风，R&B节奏，钢琴前奏，方文山词风 | 前半低沉压抑，副歌激昂豪迈 |

## WSL paths

- C: drive → `/mnt/c/Users/<Username>/`
- D: drive → `/mnt/d/`