---
name: rf-test-name-reverse-enrichment
description: 通过测试用例名格式 <funcid>_<fixid>_<en>_<cn>_<场景> 反向提取接口字段元数据，自动补 field_definitions.robot 中缺失的 ename alias。适用于 RF 测试套件评估/补全场景。
---

# RF 测试用例名反向富化（reverse enrichment）

## 适用场景

- RF 测试套件里有大量"必填字段缺失"/"非必填字段不传"/"非必填字段传空值"关键字
- 测试文件命名格式严格：`<func_id>_<fixid>_<en>_<cn>_<场景>`
- field_definitions.robot 缺少 ename 到 fixid 的映射，导致 `Get FIX ID From English Name` 找不到
- 需要在不动测试文件、不动 common.robot 的前提下补全映射

## 工作流

### 步骤 1：扫描所有测试文件，提取 (fid, ename) -> (fixid, cn_name)

测试用例名格式示例：
```
12000001_38_trade_code_证券代码_缺失_必填
12009550_15_CURRENCY_货币代码_不传_非必填
```

正则 pattern（**4 个版本，逐步放松**）：

```python
# v1: cn 纯中文（漏 cn 含 ASCII）
pat_v1 = r'{fid}_(\d+)_([a-zA-Z][a-zA-Z0-9_]*)_([\u4e00-\u9fff]+?)_(?:缺失|不传|传空值)'

# v2: cn 起始中文 + 后续 CJK/ASCII/digit/_（漏 cn 以 ASCII 起头如 "K线时间戳"）
pat_v2 = r'{fid}_(\d+)_([a-zA-Z][a-zA-Z0-9_]*)_([\u4e00-\u9fff][\u4e00-\u9fffA-Za-z0-9_]+?)_(?:缺失|不传|传空值)'

# v3: cn 至少 1 个 CJK 字符起始，0+ CJK/ASCII/digit/_（与 v2 实际相同）
pat_v3 = r'{fid}_(\d+)_([a-zA-Z][a-zA-Z0-9_]*)_([\u4e00-\u9fff][\u4e00-\u9fffA-Za-z0-9_]*?)_(?:缺失|不传|传空值)'

# v4: cn 任意非下划线非空白字符（漏 cn 含括号如 "过期时间(内部链路)"）
pat_v4 = r'{fid}_(\d+)_([a-zA-Z][a-zA-Z0-9_]*)_([^\s_]+?)_(?:缺失|不传|传空值)'
```

**推荐用 v4**，可处理 cn 含括号、引号、斜杠等情况。

### 步骤 2：按 fid 聚合到 by_fid

```python
by_fid = {}
for (fid, en), (fixid, cn) in field_meta.items():
    by_fid.setdefault(fid, {})[en] = (fixid, cn)
```

### 步骤 3：插入到 Get Interface 关键字（field_map 末尾，RETURN 前）

```python
def add_ename_to_block(block, new_entries):
    # 关键：RETURN 行可能有多个 tab 缩进（如 10388101 用 4 个 tab）
    return_m = re.search(r'(\n)(\t+RETURN\s+)', block)
    if not return_m:
        return block, 0
    insert_pos = return_m.start(1)
    additions = []
    for en, fixid, cn in new_entries:
        additions.append(f"\t# {cn} [in](auto-mapped by test ename)")
        additions.append(f"\tSet To Dictionary    ${{field_map}}    {en}    {fixid}")
    insertion = "\n" + "\n".join(additions)
    new_block = block[:insert_pos] + insertion + block[insert_pos:]
    return new_block, len(new_entries)

def replace_block(content, fid, new_block):
    pattern = r'(Get Interface ' + re.escape(fid) + r'\n)(.*?)(\n\t+RETURN|\n\*\*)'
    m = re.search(pattern, content, re.DOTALL)
    if not m:
        return content, False
    new_content = content[:m.start()] + new_block + content[m.end(3):]
    return new_content, True
```

### 步骤 4：补全判断条件

**只检查 `en not in field_map`，不要同时检查 `fixid in cn_map`**。

```python
# 错误：会跳过 fixid 已在 cn_map 的（如 10388101 的 TRDACCT fixid=448 在 cn_map 但 field_map 没 ename alias）
missing = [(en, fixid, cn) for en, (fixid, cn) in en_meta.items()
           if en not in existing_field and fixid not in existing_cn]

# 正确：只看 ename
missing = [(en, fixid, cn) for en, (fixid, cn) in en_meta.items()
           if en not in existing_field]
```

### 步骤 5：配套修改 common.robot 让 fallback 严格化

`Get FIX ID From English Name` 和 `获取字段中文名` 的 fallback 改成直接 `Fail`：

```robot
Get FIX ID From English Name
    [Arguments]    ${func_id}    ${field_name}
    ${res}=    Run Keyword    Get Interface ${func_id}
    ${field_map}=    Set Variable    ${res}[0]
    ${found}=    Run Keyword And Return Status    Dictionary Should Contain Key    ${field_map}    ${field_name}
    IF    ${found}
        ${fix_id}=    Get From Dictionary    ${field_map}    ${field_name}
        RETURN    ${fix_id}
    END
    Fail    Get FIX ID From English Name: 接口 ${func_id} 的 field_map 中找不到 ename '${field_name}'
```

**前提**：必须先验证**所有测试 ename 都在 field_map**（用步骤 1-3 补全），否则改严格后大量测试 FAIL。

## 已知坑

1. **cn 字段含 `(`、`)`、`/`**：v1/v2/v3 都漏，必须用 v4
2. **cn 以 ASCII 起头**（如 "T0算法申报号"）：v1/v2 漏
3. **RETURN 行多 tab 缩进**：用 `\t+RETURN` 而非 `\tRETURN`
4. **fallback 跳过逻辑 bug**：`fixid in cn_map` 误判
5. **cn_map 大量空（49/96）**：测试调用 fallback 路径是 `field_map[en]`，与 `cn_map` 无关，别被骗

## 验证步骤

```bash
python -m robot --dryrun --outputdir test_output_dryrun <test_dir>
# 应得：N tests, N passed, 0 failed
```

如果严格化后大量 FAIL：说明步骤 1-3 漏了一些 ename（很可能是 v4 都漏的特殊字符 cn 字段），逐个排查。

## 备份策略

```bash
# 全量备份（阶段开始时）
cp -r robot_tests_win robot_tests_win_backup_<timestamp>

# 单文件备份（修改前）
mkdir robot_tests_win_<file>_backup_<date>
cp robot_tests_win/<file> robot_tests_win_<file>_backup_<date>/
```
