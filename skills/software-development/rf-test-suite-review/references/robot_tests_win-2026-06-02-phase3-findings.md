# robot_tests_win H4+ 深度扫描 — 2026-06-02 Phase 3

## 扫描背景

继 Phase 1（直接修复）和 Phase 2（严格 fallback 部署）后，Phase 3 对 38 文件 / 778 测试用例做深度结构化扫描，发现两个架构级改进和三个已知坑。

## 架构改进

### 1. ${OUT_PARAMS_JSON} 移除 → field_definitions 原生 out_list

**旧方案**：common.robot 中硬编码 JSON 字符串，列出每个接口的出参 FIX ID 列表。新增接口需同时改 field_definitions.robot 和 common.robot，维护成本高。

**新方案**（2026-06-02 实施）：
- field_definitions.robot 中每个 `Get Interface {func_id}` 块增加 `out_list`
- `Verify Out Params Structure` 调用 `Get Interface ${func_id}` → `res[5]` 读取 out_list
- 删除 `${OUT_PARAMS_JSON}` 变量（省 7.8KB）

**迁移步骤**：
1. 所有 26 个 Get Interface 块补 `${out_list}=    Create List`（之前 10 个有但缺初始化，16 个完全没有）
2. 所有 26 个 RETURN 语句补 `${out_list}` 为第 6 个返回值
3. Verify Out Params Structure 加双层 guard：
   - `Run Keyword And Return Status    Get Interface ${func_id}` — 转发测试调 12 系列 func_id 时不 crash
   - `Get Length ${out_list} == 0` — 16 个柜台透传接口无出参时跳过

### 2. maLbmTest.xml 出参提取

16 个 103 系列柜台透传接口的出参字段全部从 `maLbmTest.xml` 提取（gbk 编码），共 427 个出参字段。之前 4 个 KCOS*文档.xml 都不含这些 func_id。

**提取脚本**：
```python
with open('maLbmTest.xml', 'r', encoding='gbk', errors='replace') as fh:
    content = fh.read()

for fid in missing_ids:
    pattern = rf'<lbm funcid="{fid}"[^>]*>(.*?)</lbm>'
    match = re.search(pattern, content, re.DOTALL)
    out_fixes = re.findall(r'<out[^>]*fix="(\d+)"', match.group(1))
```

## 已知坑

### 坑 1: 多行 RETURN 续行导致 "Keyword defined multiple times"

**症状**：`field_definitions.robot` 报 "Creating keyword 'RETURN' failed: Keyword with same name defined multiple times."

**根因**：部分 `Get Interface` 块中 RETURN 是多行续行格式：
```
\tAppend To List    ${out_list}    9155
RETURN    ${field_map}    ${cn_map}    ${type_map}    ${in_list}    ${req_list}    ${out_list}
    ${field_map}    ${cn_map}    ${type_map}    ${in_list}    ${req_list}
    ${field_map}    ${cn_map}    ${type_map}    ${in_list}    ${req_list}
```

当插入 `Append To List ${out_list}` 到 RETURN 前时：
- 替换可能只命中第一行（丢失了 tab 缩进 → 变成新 keyword）
- 续行变成孤儿（没有 RETURN 前缀，但仍缩进在 keyword body 中）

**修复脚本**：
```python
# 1. 删所有孤儿续行（空格缩进的 ${field_map}...${req_list} 行，前面没有 RETURN）
pattern = r'^\s{2,}\$\{field_map\}\s+\$\{cn_map\}\s+\$\{type_map\}\s+\$\{in_list\}\s+\$\{req_list\}\s*$'
content = re.sub(pattern, '', content, flags=re.MULTILINE)

# 2. 补缩进到未缩进的 RETURN
lines = content.split('\n')
for i, line in enumerate(lines):
    if line.startswith('RETURN') and not line.startswith('\t') and not line.startswith(' '):
        lines[i] = '\t' + line
```

本次清理了 **360 行**孤儿续行。

### 坑 2: '非必填' 包含 '必填' 子串导致分类错误

```python
# 错误写法
if '必填' in name:    tag = '[必填缺失]'     # 会匹配到 '非必填' 中的 '必填'
elif '非必填' in name: tag = '[非必填缺失]'   # 永远不会执行

# 正确写法 — 先匹配更具体的模式
if '_不传_非必填' in name:    tag = '[非必填-不传]'
elif '_传空值_非必填' in name: tag = '[非必填-传空]'
elif '_缺失_必填' in name:    tag = '[必填-删除]'
elif '_ALL_必填字段缺失' in name: tag = '[ALL必填]'
```

### 坑 3: 转发测试的 func_id 跨系列

转发测试（如 `10388101_12000030_业务_正常下单`）中 `Verify Out Params Structure` 可能传入 12 系列 func_id。但 field_definitions.robot 只有 103 系列块（suite cleanup 后删了 12 系列）。

**解决**：`Verify Out Params Structure` 的第一行是 `Run Keyword And Return Status    Get Interface ${func_id}`，不存在时 `Pass Execution` 优雅跳过。不报错。

## 测试覆盖分布

| 类型 | 数量 | 占比 |
|------|------|------|
| 非必填-不传 | 319 | 41.0% |
| 非必填-传空 | 319 | 41.0% |
| 必填-删除 | 79 | 10.2% |
| ALL_必填字段缺失 | 26 | 3.3% |
| 入参映射(转发) | 35 | 4.5% |

所有 26 个业务接口文件 100% 为字段删除测试，零业务逻辑测试、零出参校验。
