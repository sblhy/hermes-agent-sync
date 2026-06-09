# Hermes Agent 同步仓库

## 同步内容

| 内容 | 方式 | 频率 |
|------|------|------|
| memories/ skills/ config/ | Git push/pull | 手动 |
| state.db (207MB) | 百度网盘 | 换电脑时 |

## 跨机工作流

### A电脑 → 云 → B电脑

```bash
# A电脑：上传 state.db 到百度网盘
cd D:/hermes-agent-sync && bash sync-state-to-cloud.sh

# 等百度网盘同步完成...

# B电脑：从百度网盘下载 state.db
cd D:/hermes-agent-sync && bash sync-state-from-cloud.sh

# B电脑：拉取最新 skills/memories
cd D:/hermes-agent-sync && git pull origin master && bash sync.sh pull
```

## Git 同步（skills/memories/config）

### A电脑：上传更新
```bash
cd D:/hermes-agent-sync && bash sync.sh push
```

### B电脑：下载更新
```bash
cd D:/hermes-agent-sync && bash sync.sh pull
```
