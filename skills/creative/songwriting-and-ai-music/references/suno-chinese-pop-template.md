# Suno Chinese Pop Song Generation Reference

## Quick-Start Template

### Lyrics Template (copy and modify)
```
[Intro]

[Verse 1]
第一段主歌内容...
描写细节和场景...

[Pre-Chorus]
过渡段落...
情绪逐步推高...

[Chorus]
副歌核心内容...
最强记忆点...
重复或变化...

[Verse 2]
第二段主歌...
新的故事情节...

[Chorus]
副歌重复或升级...

[Bridge]
桥段转折...
换一个视角或情绪...

[Chorus]
最后一次副歌...
最强爆发...

[Outro]
结尾收束...
渐渐淡出或点题...
```

### Style Description Template (200-400 chars)
```
Chinese R&B, hip-hop, slow tempo, melancholic, rap-singing,
atmospheric, dark-city vibe, emotional vocals, verse-chorus-bridge structure,
keyboard, drums, synth, soft-build, emotional-climax
```

---

## Chinese Pop/R&B Style Presets

### 氛围忧郁型 (Melancholic)
```
Chinese R&B, hip-hop, slow tempo, melancholic, rap-singing,
dark-city night atmosphere, emotional male vocal, piano, soft drums,
building to emotional climax, minor key, atmospheric pad
```

### 轻快阳光型 (Upbeat)
```
Chinese pop, upbeat, happy, bright, melodic,
sweet female vocal, acoustic guitar, piano, drums,
summer vibe, major key, catchy melody, bouncy rhythm
```

### 嘻哈说唱型 (Hip-hop Rap)
```
Chinese hip-hop, rap, aggressive, energetic, street style,
male rap vocal, heavy bass, 808 drums, synth, confident,
dark beat, fast flow, urban night mood
```

### 抒情 ballad 型
```
Chinese ballad, emotional, slow, acoustic,
soulful vocal, piano, strings, soft drums,
heartfelt, minor key, emotional breakdown, gradual build
```

### 周杰伦风格型 (Jay Chou Style)
```
Chinese R&B, hip-hop fusion, melodic rap, nostalgic,
male vocal with slight rasp, piano, guitar, drums, synth,
atmospheric, minor-to-major shift, emotional verse,
chorus with powerful delivery, slow-build, dark-city nostalgia
```

---

## Tag Quick Reference

### 结构标签
`[Intro] [Verse] [Pre-Chorus] [Chorus] [Post-Chorus] [Bridge] [Interlude] [Outro] [End]`

### 人声标签
`[Rap] [Melodic] [Harmonies] [Whispered] [Powerful] [Soulful]`

### 情绪标签
`[Melancholic] [Nostalgic] [Euphoric] [Dark Atmosphere] [Dreamy] [Building Energy] [Emotional Climax]`

### 乐器标签
`[Piano] [Guitar] [Drums] [Bass] [Synth] [Strings] [808] [Violin]`

---

## mmx-cli Music Generation (MiniMax CLI)

mmx-cli generates music via MiniMax API. Works well for Chinese vocals, no browser needed.

**Setup:**
```bash
apt-get install -y nodejs npm
npm install -g mmx-cli
mmx auth login --api-key sk-cp-xxxxx
```

**Generate (Jay Chou style example):**
```bash
cd /root/.hermes/hermes-agent  # output goes to CWD
mmx music generate \
  --prompt "Chinese R&B, hip-hop fusion, melodic rap, male vocal with slight rasp, piano, guitar, drums, synth, nostalgic dark-city night atmosphere, minor-to-major shift, emotional verse building to powerful chorus, slow-build, atmospheric, Jay Chou style" \
  --lyrics "[Verse]
窗外的霓虹灯闪不停
我坐办公室敲着代码
别人早回家追剧到深夜
只有我还在写 bug

[Pre-Chorus]
咖啡已经凉透
文档还没写完

[Chorus]
加班加班使我快乐
键盘敲出星星闪烁
代码跑完就是我最嗨的时刻
这才是我人生的舞台" \
  --style "Chinese R&B, hip-hop, Jay Chou style, melodic rap"
```

**Output:** `music_YYYY-MM-DD-HH-MM-SS.mp3` in current working directory.
**Copy to Windows:** `cp music_*.mp3 /mnt/c/Users/<Username>/Desktop/<title>.mp3`

**WSL note:** Output always goes to CWD at time of command, not to `~`. `cd` to target dir first, or locate with `find /root -name "music*.mp3"`.

---

## Chinese-Specific Tips

1. **语言**: 歌词直接写中文，Suno 对中文支持较好
2. **拼音提示**: 遇特殊读音可加括号标注，如 "公司(gong si)"
3. **英文混入**: 适当加入英文 hook 更洗脑
4. **情感强度**: 中文歌曲适合从低到高的情绪递进，bridge 要有转折
5. **长度控制**: 完整歌曲建议 3-4 分钟，注意歌词不要太满

---

## Jay Chou 周杰伦风格要点

- R&B + Hip-hop 融合
- 旋律说唱 (melodic rap)
- 钢琴、吉他、鼓点为主
- 情绪从忧郁递进到爆发
- 常用 "narrative verse → emotional chorus" 结构
- 歌词要有画面感，描写细节
- 副歌要有强记忆点的 hook
