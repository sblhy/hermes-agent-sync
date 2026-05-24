# Hermes Agent 同步仓库

## 同步内容

✅ `config.yaml` - 主配置文件
✅ `SOUL.md` - 灵魂配置
✅ `.env` - 环境变量
✅ `auth.json` - 认证信息
✅ `memories/` - 用户记忆和偏好
✅ `skills/` - 所有 skills (85个)
✅ `sync.sh` - 同步脚本

❌ `sessions/` - 本机会话（不同步）
❌ `state.db` - 状态数据库（不同步）
❌ `cache/` - 缓存（不同步）
❌ `logs/` - 日志（不同步）

## 同步方法

### A电脑：上传更新
```bash
cd ~/.hermes && ./sync.sh push
```

### B电脑：下载更新
```bash
cd ~/.hermes && ./sync.sh pull
```

### 自动同步（pull + push）
```bash
cd ~/.hermes && ./sync.sh both
```

## 首次设置（B电脑）

```bash
# 克隆仓库到本地 hermes 目录（会覆盖现有配置，请先备份）
git clone https://github.com/sblhy/hermes-agent-sync.git ~/.hermes_tmp
# 合并到现有 hermes 配置
cd ~/.hermes_tmp
git checkout --orphan temp_master
git commit -m "Init from remote"
cd ~
# 手动合并关键文件，或联系 A 电脑用户协助
```

## 注意事项

1. **首次 clone 需要备份**：B 电脑如果已有 hermes 配置，先备份
2. **auth.json 包含 API key**：已同步，安全存储在私人仓库
3. **sessions 不会同步**：每次使用都是全新会话，正常现象
4. **冲突处理**：如果两台电脑同时修改，先 pull 再 push

## 仓库地址

https://github.com/sblhy/hermes-agent-sync
