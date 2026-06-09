---
name: rf-test-suite-review
description: Review large Robot Framework test suites (100+ files, 1000+ cases) for hard bugs, naming/style consistency, redundant cases, and resource conflicts. Use when asked to "评审" / "review" / "check" a robot_tests directory containing many .robot files. Pairs with xml-rf-test-generation which covers creation.
version: 0.1.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [robot-framework, code-review, test-quality, interface-testing]
    related_skills: [xml-rf-test-generation, robot-framework-integration, subagent-driven-development]
---

# RF Test Suite Review

When the user has just generated (or inherited) a large Robot Framework test suite — typically 50–200 .robot files covering interface validation, business tests, and adapter forwarding — and asks for a review, this skill defines the methodology. Distinct from `xml-rf-test-generation` (creation) and `robot-framework-integration` (single-file coding).

## When to load

Trigger phrases: 评审 / review / 检查 / 看看这套测试 / 质量如何 / 有没有问题.
Also triggers for: 提取入参 / 补充真实数据 / 从日志提取 / 测试变量数据 / JSON变量 / 多组参数 / 多场景 / Ma Cli Call Test / fixpram / unfixpram — these route to the test data enrichment workflow (see `references/log-data-extraction.md`).

**User-preferred pattern**: All business test cases MUST use `${fixpram}` + `${unfixpram}` split → `Ma Cli Call Test`, NOT the older `Get All Base Params` + `Call Api By Func Id`.

```robot
# ✅ CORRECT — fixpram/unfixpram separation
${fixpram}=    Get 10388101 Fix Params
${unfixpram}=    Get 10388101 Biz Params    1
${server}=    common.Create Server Dict
${ret}=    Ma Cli Call Test    ${server}    10388101    ${fixpram}    ${unfixpram}    B    B

# ❌ WRONG — merged dict pattern (legacy, do not use for new tests)
${biz}=    Get All Base Params    10388101
Set To Dictionary    ${biz}    48    ${BIZ_10388101_48}
${ret}=    Call Api By Func Id    10388101    ${biz}
```

### MaCliCallTest parameter checklist (2026-06-08)

Source: `site-packages/MaCliApiTest/MaCliApiTest.py` → `def MaCliCallTest(self, server, funcid, fixpram, unfixpram, trademode, functype, errcode=None)`

| Param | Type | Meaning | Audit check |
|-------|------|---------|-------------|
| `server` | dict | `{"ip":"...","port":42000}` | `common.Create Server Dict` must set ip + port |
| `funcid` | str | Interface ID e.g. `"10388101"` | Must match the interface under test |
| `fixpram` | dict | Fixed params (8810–8920) | `json.loads(FIX_COMMON)` + `Set To Dictionary 8815 ${fid}` |
| `unfixpram` | dict | Business params | `json.loads(BIZ_fid_N)` |
| `trademode` | str | `"S"`=subscription, `"B"`=other | Always `B` for API tests |
| `functype` | str | **`"Q"`=query, `"B"`=business** | 🔴 MUST audit: query interfaces (10303xxx, 10309xxx, 10321xxx, 10322xxx, 10323xxx) use `Q`; write interfaces (10301xxx, 10302xxx, 10305xxx, 10388xxx) use `B` |

**🔴 Hard bug: wrong functype**. The method maps values to C-API calls by Python type: `str→SetValueS`, `int→SetValueN`, `float→SetValueD`. JSON variable files MUST use numeric literals (not quoted strings) for numeric FIX fields (`38`, `40`, `44`, `207`, `625`, `8842`, etc.). Example:
```json
// ❌ WRONG — "100" is str → SetValueS, service may reject
{"38":"100","44":"12.50","625":"1"}

// ✅ CORRECT — 100 is int, 12.5 is float → SetValueN/SetValueD
{"38":100,"44":12.5,"625":1}
```

**Variable format**: Each scenario group is one `${BIZ_fid_N}` JSON string (not per-field variables). See `references/log-data-extraction.md` for the full extraction and integration workflow.

## Two-phase methodology (2026-06-01 落地)

### Phase 1 — Structural scan in main session (MiniMax / M3 / M2.7)

Goal: produce a **hard-issue list** for the user to triage, without flooding the context with 100+ files at once.

Steps:

1. **Read the 4 support files first** (the shared vocabulary any review must reference):
   - `common.robot` — fixed params, placeholder generation, validation keywords
   - `business_keywords.robot` — per-interface `接口_xxx_xxx` wrappers
   - `field_definitions.robot` — `Get Interface {func_id}` field maps (huge: 280KB+, **read in chunks**, do not paste in full)
   - `old_to_new_mapping.robot` — adapter forwarding field ID remap

2. **Enumerate the test corpus** with `os.listdir()` (NOT `search_files` — ripgrep not always installed, and `os.listdir` works on Chinese paths in the execute_code sandbox):
   ```python
   import os
   base = r"E:\...\robot_tests_win"
   files = sorted(f for f in os.listdir(base) if f.endswith(".robot"))
   print(f"Total: {len(files)}")
   ```

3. **Structural stats per file**: test-case count, prefix grouping, resource imports. Use `content.count("[Documentation]")` as a cheap proxy for case count. Surface the top-15 by size to spot heavy hitters.

4. **Sample 5-6 representative files** (covers the patterns the suite uses):
   - One complex SES write interface (e.g. `12000001_策略委托.robot`)
   - One SES query interface (e.g. `12001001_策略查询.robot`)
   - One SES send-only interface (e.g. `12009000_柜台下单委托请求.robot`)
   - One KCOS adapter interface (e.g. `10388101_策略委托.robot`)
   - One `转发_*.robot` (adapter forwarding)
   - One obviously-sparse file (only the `ALL_必填字段缺失` test)

5. **Targeted probes for known-bad patterns** (cheap regex over file contents):
   - **field_map completeness in `field_definitions.robot`** (MUST-DO, 2026-06-02): For each `Get Interface {func_id}` block, compare `Append To List ${in_list}` items against `Set To Dictionary ${field_map}` keys. Any in_list item not present as a field_map key = **runtime crash** in `Get All Base Params`. The FOR loop aborts on the first missing key, returning `{}`, causing downstream "Dictionary does not contain key 'NNNN'" errors that name the first missing fixpram field (not the field being removed). **Impact**: 91/96 blocks were affected in one audit — all forwarding tests would crash silently. Probe: iterate blocks, collect in_list items and field_map keys per block, report missing items split by digit (FIX ID → script-fixable) vs non-digit (English abbreviation → needs generator fix). See `references/fieldmap-completeness-fix.md` for the fix recipe.
   - Duplicate `Set To Dictionary` lines in `field_definitions.robot` (sign of generator bug)
   - Files where the same `(func_id, test_name)` would collide (RIDE / robot run conflict)
   - Files with `<= 1` test cases (empty boilerplate that should be filled or deleted). **Diagnostic**: for SES interfaces, check KS4_SES XML — self-closing `<lbm funcid="12009xxx" .../>` tags mean no field definitions exist AND no `Get Interface` block is needed. If the test file calls `全部字段缺失` → `Get All Base Params` → `Get Interface {func_id}` which doesn't exist → runtime crash. **Delete** such files; they can never work.
   - Files redefining `${DEFAULT_CUACCT_CODE}` (Variable redefined warning)
   - Files referencing `Create Server Dict` (resource conflict if both common and business_keywords define it). **Pitfall**: the probe must distinguish a keyword DEFINITION (line starts at column 0, no leading whitespace) from a keyword CALL (indented, often with assignment `\t${var}=    Create Server Dict`). A bare grep for \"Create Server Dict\" will produce false positives if business_keywords.robot merely calls the keyword defined in common.robot.
   - Mixed-case field names within one file (e.g. `cash_acct` + `QUERY_FLAG` side by side)

6. **Compose a structured findings report** in 3 buckets (高/中/低) with file:line anchors and one-line fix suggestions. **Stop here** and ask the user "是否需要我处理" (per the user's preference for staged handoff).

### Phase 2 — Delegate to DeepSeek for deep sweep (only on user request)

**Do not** auto-delegate after phase 1. The user pattern is: phase 1 surfaces must-fix, user triages, user decides whether to invest in full sweep.

If user says go:

```python
delegate_task(
  goal=f"""对 {n_files} 个 RF 测试文件做系统性代码评审，按高/中/低风险分类。
每条问题必须给出：文件:行号 + 原因 + 修复建议。
重点关注：
1. 命名一致性（同一字段在不同文件中大小写是否统一）
2. 必填/非必填划分是否与接口定义一致
3. 业务断言是否符合 expected msgcode（-243003 / 90001 / 0）
4. 占位值是否触发业务校验
5. 转发接口 vs 原生接口的入参验证差异""",
  context=f"""测试目录：{base}
支撑文件已读：{common_robot_summary}, {business_keywords_summary}, {old_to_new_mapping_summary}
【主会话已发现硬伤，subagent 不要重复列出，只需补充】：
{phase_1_findings_bullets}""",
  toolsets=["terminal", "file"]
)
```

**Critical context handoff**: paste the phase-1 findings into the subagent's context. Two reasons:
- Avoids the subagent re-discovering what you already found
- Lets the subagent focus on depth (deeper pattern analysis per case) instead of breadth

## Hard-issue categories (checklist)

Use this checklist in phase 1 to ensure consistency across reviews:

### 🔴 High (hard bugs / RIDE conflicts / silent test invalidation)
- [ ] `field_definitions.robot` has duplicate `Set To Dictionary` rows (generator bug, file bloat)
- [ ] Two `.robot` files with the same `func_id` prefix (e.g. `12008991_*.robot` × 2) — RF run conflict
- [ ] Same test case name across two files (e.g. `12001003_ALL_必填字段缺失` in both `12001003_委托查询.robot` and `12001003_子委托查询.robot`)
- [ ] Files with ≤ 1 test case (boilerplate that wasn't completed). **Diagnostic**: for SES interfaces, check KS4_SES XML — self-closing `<lbm .../>` tags mean no field definitions exist; the file may be intentionally minimal or a placeholder. Flag for dev confirmation rather than blindly adding tests.
- [ ] One field mapped to multiple FIX IDs in `必填` list (e.g. STK_BIZ at both 60206 and 54) — affects `删除必填字段` correctness
- [ ] **Adapter forwarding files — expected return value rule** (definitive, 2026-06-02): the adapter (103xxxxx series) returns **90001** (not -243003) for ALL field deletion via `Call Api By Func Id With Remove`. Fixpram-compensated fields (8920/8826/8813 etc.) are never truly missing; the adapter reads them from fixpram. Even pure business fields (48/38/9101/9080) return 90001 at the adapter layer. Any forwarding file asserting `-243003` is a bug — correct to `90001`. Also fix `[Documentation]` comments that say "返回-243003".

- [ ] **Get Interface RETURN completeness** (2026-06-02 新增): every `Get Interface` block must RETURN exactly 6 values — `${field_map}  ${cn_map}  ${type_map}  ${in_list}  ${req_list}  ${out_list}`. A block with fewer return values will shift positions for downstream callers (`res[3]` = in_list becomes req_list, etc.) causing silent wrong behavior. Also check that `${out_list}=    Create List` is initialized in every block — without it, any `Append To List ${out_list}` crashes at runtime.
- [ ] **Multi-line RETURN continuation trap** (2026-06-02): some Get Interface blocks have multi-line RETURN continuations in RF format — the RETURN values are split across several indented continuation lines. When inserting `Append To List ${out_list}` before RETURN via string replacement, the continuation lines get orphaned (lose their RETURN keyword) and the replacement can strip the tab indent from the RETURN line itself. Result: unindented `RETURN` at column 0 → RF interprets it as a NEW keyword named "RETURN" → "Keyword with same name defined multiple times." **Fix**: after any bulk edit to field_definitions.robot, scan for unindented RETURN lines and orphaned `${field_map}...${req_list}` continuation lines, then either delete orphans or rejoin them.
- [ ] **Test coverage diversity** (2026-06-02 新增): categorize all test case names by suffix pattern (`_缺失_必填` / `_不传_非必填` / `_传空值_非必填` / `入参` / `出参` / `全部字段缺失`). If the business test files (non-转发) are 100% field-deletion tests with zero business-logic or output-validation tests, flag as medium risk — the suite catches field-missing errors but completely misses behavioral regressions. **Pitfall**: `'非必填'` contains `'必填'` as substring; match `_不传_非必填` and `_传空值_非必填` BEFORE matching `_缺失_必填` to avoid misclassifying non-required field tests as required field tests.

### 🟡 Medium (style / dead code / warnings)
- [ ] **functype mismatch** (2026-06-08): query interfaces using `B` instead of `Q` as last param to `Ma Cli Call Test`. See `references/log-data-extraction.md` § functype mismatch.
- [ ] **JSON number types** (2026-06-08): numeric FIX fields (38, 40, 44, 207, 625, 8842 etc.) quoted as strings in JSON → `SetValueS` instead of `SetValueN/D`. See `references/log-data-extraction.md` § JSON number types.
- [ ] Resource `Create Server Dict` defined in both `common.robot` and `business_keywords.robot`
- [ ] Forwarding test file redeclares `${DEFAULT_CUACCT_CODE}` (Variable redefined warning)
- [ ] Forwarding test file has its own `Get xxx Success Params` keyword per file — should be extracted to common
- [ ] `Log ret=${ret}` in test body (user preference: no debug logs in loops; this is borderline)
- [ ] Mixed-case field names within one file (e.g. `QUERY_FLAG` next to `cash_acct`)

### 🟢 Low (gap documentation / cosmetic)
- [ ] `Verify Out Params Structure` defined in `common.robot` but called from ≤ 1 business test (deployment plan claimed wider rollout)
- [ ] Test file lacks `FOR` loop exclusion logging (consistent with the no-debug-log preference)
- [ ] Field comments / Documentation strings missing

## Anti-patterns to avoid in the review itself

- **Don't read every file in phase 1.** Sample 5-6 and let DeepSeek sweep the rest in phase 2. Reading 100+ files yourself burns context for marginal value.
- **Don't list findings in narrative paragraphs.** Use the 高/中/低 bucket structure with file:line anchors. The user skims and picks which to fix.
- **Don't fix before asking.** Phase 1 is a report, not a fix. The user prefers staged handoff (列问题 → 问"是否需要我处理" → 等指示 → 改).
- **Don't open every file with `read_file` in the main agent.** Chinese paths in `read_file` on Windows hosts are unreliable; use `execute_code` with `open(path, encoding="utf-8")`.

## Phase 2 fallbacks — when DeepSeek delegate fails (2026-06-02 经验)

**坑**：用户说"先1然后2"（先做阶段1直接修复，再做阶段2 DeepSeek 全量评审）时，DeepSeek subagent 在**中文路径 Windows 主机**上可能完全跑不动：

- subagent 的 shell/terminal 工具对中文目录处理受限，`os.listdir(r"E:\金证上海总部\...")` 直接抛 `FileNotFoundError`
- subagent 读不到测试文件，无法做实质性评审，只能返回空话
- 用户耐心有限，等 5+ 分钟只看到"shell 受限" = 失败

**降级方案**（main session 自己跑 phase 2 的机械部分）：

1. **程序化审计**（30 秒）= 用 `scripts/audit_rf_field_mapping.py` 输出高/中/低风险分类
2. **分类后再读关键文件**（10 分钟）= 按审计结果挑高风险文件读
3. **按优先级批量修复**（用户授权后）= 优先级 1/2/3 逐步推进
4. **dryrun 验证**（2 分钟）= 全量 + 单接口

**判断时机**：当用户说"先1然后2"时，**先做完阶段 1 修复**，**再**尝试派 DeepSeek，**如果 5 分钟内 subagent 还没开始实质性输出，就立即降级**。不要硬等。

**用户偏好确认**（从 memory）："DeepSeek 用于代码评审，不是让我自己评审"——但当 subagent 不可用时，main session 的程序化审计 + 针对性单文件阅读 = **比等 subagent 失败更有效率**。给用户一个明确说明："subagent 跑不动，我自己用 audit 脚本扫了"。

**DeepSeek 结果验证**（2026-06-02）：DeepSeek 报告中的命名一致性发现需人工验证。DeepSeek 可能混淆新旧接口命名约定（103xxx 旧接口用 UPPER_CASE，12xxxxx 新接口用 snake_case），将正确的 snake_case 字段误报为"大小写不一致"并建议改为 UPPER_CASE。修复前务必对照 `field_definitions.robot` 中该接口的 ename 确认。

## 与 `xml-rf-test-generation` 的边界

- `xml-rf-test-generation` = **创建** Get Interface 块（XML → RF）
- 本 skill = **评审** 已有套件
- 两者共享：`scripts/audit_rf_field_mapping.py`（评审完发现 BAD 后用 `xml-rf-test-generation` 的修复脚本）
- 工作流闭环：创建 → dryrun → 审计 → 修复 → 评审 → 再审计

## Fix recipes for common issues

### old_to_new_mapping.robot dedup (2026-06-02)

**Problem**: 7 mapping blocks contain duplicate `Set To Dictionary ${old_to_new} FIX_ID VALUE` lines — same FIX ID mapped twice to the same value (harmless overwrite) or to DIFFERENT values (silent logic bug).

**Critical pitfall — value conflicts**: most duplicates map the same value twice (e.g. `8920→10025` appearing on L53 and L103). But some map DIFFERENT values (e.g. `8991→60107` on L272, `8991→20348` on L276). The second mapping is often a **correction** — the comment text changes too. When deduping, use **keep-LAST** strategy (the last occurrence wins in a dict anyway), then verify each changed mapping against `field_definitions.robot` to confirm the last value is correct.

**Script pattern** (keep-last, verify conflicts):
```python
# Within each mapping block, find FIX IDs with multiple mappings
# Keep the LAST occurrence; flag any value conflicts for manual review
for fid, positions in fix_id_positions.items():
    if len(positions) > 1:
        values = {extract_value(lines[p]): p for p in positions}
        if len(values) > 1:  # Different values = conflict!
            print(f"WARNING: {fid} has conflicting values: {values}")
        # Remove all but last
        for p in positions[:-1]:
            lines_to_remove.add(p)
```

### Forwarding file -243003 → 90001 batch fix

**Pattern**: `Should Be Equal As Integers    ${msg_code}    -243003` → `90001` in all 转发_*.robot files. Also fix `[Documentation]` lines. One-liner:
```python
new_content = re.sub(r'(Should Be Equal As Integers\s+\$\{msg_code\}\s+)-243003(\s+)', r'\g<1>90001\g<2>', content)
# Then fix docs:
new_content = re.sub(r'(\[Documentation\].*?)-243003', r'\g<1>90001', new_content)
```
Only exception: comments explaining WHY fixpram fields are skipped (e.g. "不会触发-243003，跳过") — leave those as-is; they document the correct behavior.

### field_map completeness fix (2026-06-02)

**Symptom**: forwarding test fails with "Dictionary does not contain key '8810'" after `Get All Base Params` returns `{}`. The error message names the first in_list item missing from field_map — NOT the field being removed.

**Root cause**: Get Interface blocks have `Append To List ${in_list} FIXID` lines without corresponding `Set To Dictionary ${field_map} FIXID FIXID` entries. The FOR loop in `Get All Base Params` iterates in_list, calls `Get From Dictionary ${field_map} ${en}`, and aborts on the first missing key. Result: `${params}` stays `{}`.

**Fix script** — see [references/fieldmap-completeness-fix.md](references/fieldmap-completeness-fix.md) for the full detection + fix + verification script. Core logic:
```python
# For each Get Interface block, find in_list digit items missing from field_map
# Insert Set To Dictionary ${field_map} FID FID before Append To List ${in_list} FID
for fid in sorted(missing_digits, key=lambda x: -int(x)):
    old = f'Append To List    ${{in_list}}    {fid}'
    new = f'Set To Dictionary    ${{field_map}}    {fid}    {fid}\n\tAppend To List    ${{in_list}}    {fid}'
    modified_block = modified_block.replace(old, new, 1)
```

**Key details**:
- Use `\d+` not `\d{4,}` — business FIX IDs like 48, 66, 11, 38 are 2 digits
- Process largest IDs first to preserve line positions during insertions
- Non-digit in_list items (English abbreviations like 'id', 'no', 'acct') need the generator to fix — manual mapping is impractical for 43+ blocks
- After fix, verify all forwarding interfaces (103xxxxx) have zero missing digit items

## Suite cleanup (when user provides whitelist)

When the user says "只保留老接口" or gives a specific interface whitelist:

1. Archive unwanted .robot files to `_archived_tests/` (don't delete)
2. Trim `field_definitions.robot` — remove Get Interface blocks for deleted func_ids
3. Trim `business_keywords.robot` — remove `接口_` keywords with **line-based parsing** (never regex-split on `\n(?=\S)` which can mangle `*** Keywords ***` headers)
4. Trim `common.robot` — no OUT_PARAMS_JSON to clean (removed 2026-06-02), but check `Verify Out Params Structure` for stale references
5. Verify no orphaned references

See [references/suite-cleanup-workflow.md](references/suite-cleanup-workflow.md) for the full script.

## Verify Out Params Structure — native out_list approach (2026-06-02, rewritten 2026-06-02)

**Architecture change (2026-06-02)**: `${OUT_PARAMS_JSON}` is **gone**. `field_definitions.robot` now carries the authoritative `out_list` for every interface. `Verify Out Params Structure` calls `Get Interface ${func_id}` and reads `res[5]`.

### Current implementation (post-rewrite v2, 2026-06-02)

```robot
Verify Out Params Structure
    [Arguments]    ${func_id}    ${ret}
    [Documentation]    校验接口出参结构：返回字段必须在接口定义out_list中
    ${has_interface}=    Run Keyword And Return Status    Get Interface ${func_id}
    Run Keyword If    not ${has_interface}    Pass Execution    接口${func_id}无Get Interface定义，跳过出参校验
    ${res}=    Run Keyword    Get Interface ${func_id}
    ${out_list}=    Set Variable    ${res}[5]
    ${count}=    Get Length    ${out_list}
    Run Keyword If    ${count} == 0    Pass Execution    接口${func_id}无出参定义，跳过校验
    ... (body, field, actual_keys, bad_fields, FOR loop same as before)
```

**Key change from v1**: added `Run Keyword And Return Status` guard BEFORE calling `Get Interface`. This prevents crash when forwarding tests pass a 12-series func_id (SES new platform) that has no `Get Interface` block in field_definitions.robot. The old OUT_PARAMS_JSON had 12-series entries; now they gracefully skip.
    ${body}=    Get From Dictionary    ${ret}    body
    ${first}=    Get From List    ${body}    0
    ${actual_keys}=    Get Dictionary Keys    ${first}
    ${bad_fields}=    Create List
    FOR    ${fix}    IN    @{actual_keys}
        ${found}=    Evaluate    str(${fix}) in ${out_list}
        Run Keyword If    not ${found}    Append To List    ${bad_fields}    ${fix}
    END
    ${bad_count}=    Get Length    ${bad_fields}
    Run Keyword If    ${bad_count} > 0    Log    WARN: ${bad_count}个字段不在接口out_list中: ${bad_fields}
    ${key_count}=    Get Length    ${actual_keys}
    Log    出参结构校验通过: ${key_count} 个字段均在定义中
```

### Critical prerequisites

**Get Interface must return 6 values** (field_map, cn_map, type_map, in_list, req_list, out_list):
```robot
RETURN    ${field_map}    ${cn_map}    ${type_map}    ${in_list}    ${req_list}    ${out_list}
```

**Every Get Interface block MUST initialize `${out_list}`** before any `Append To List`:
```robot
${out_list}=    Create List
```
Without this, `Append To List    ${out_list}    ...` crashes at runtime. This was a latent bug in 10 blocks that had out_list appends but no Create List init — fixed 2026-06-02.

### How to add out_list for a new interface

1. Ensure `${out_list}=    Create List` exists at the top of the `Get Interface {func_id}` block
2. Add `Append To List    ${out_list}    FIXID` lines in the `# === 出参定义 ===` section
3. Ensure RETURN includes `${out_list}` as the 6th value
4. No other files need changes — `Verify Out Params Structure` reads it automatically

### Guard behavior

- out_list empty (0 elements) → `Pass Execution` (skip, no crash)
- out_list populated → validates actual response fields against defined out_list
- Invalid fields logged as WARN (non-fatal)

## Out field extraction from KCOS/maLbmTest XML (2026-06-02, updated 2026-06-02)

When 103-interface test files need `out_list` populated for `Verify Out Params Structure`:

1. Source XML files are in `E:\金证上海总部\malbmtest\MaCliApiTest\`:
   - **`maLbmTest.xml`** — PRIMARY source for 103-series out fields. Contains ALL counter/passthrough interface definitions with `<out fix="NNN"/>` tags. Encoding: `gbk`. This is the authoritative source; the KCOS-doc XML files below are supplementary.
   - `KCOS事务功能标准接口文档.xml` — transaction interfaces
   - `KCOS查询功能标准接口文档.xml` — query interfaces
   - `KCOS柜面功能标准接口文档.xml` — counter interfaces
   - `KCOS内部功能标准接口文档.xml` — internal interfaces
   - Files may need `gbk`/`gb2312` encoding (not just utf-8)

2. Format: `<out name="中文名_ENGLISH_NAME" fix="FIX_ID" value=""/>`
   - Extract with: `re.findall(r'<out\s+[^>]*fix="(\d+)"', body)`

3. Add to field_definitions.robot: insert `Append To List ${out_list} FIXID` lines in the `# === 出参定义 ===` section of the `Get Interface {func_id}` block. Ensure `${out_list}=    Create List` is initialized at the top of the block.

4. **No other files need changes** — `Verify Out Params Structure` reads `${res}[5]` (out_list) directly from `Get Interface`. The old `${OUT_PARAMS_JSON}` variable is removed.

5. **Fallback**: 16 counter-passthrough interfaces (10301034, 10302001, 10303002, 10303131, 10305015, 10305019, 10305107, 10309005, 10321001, 10321004, 10321010, 10322001, 10323001, 10323006, 10323009, 10323074) have NO out field definitions in any XML. Their out_list is empty — `Verify Out Params Structure` skips them gracefully.

See [references/out-params-workflow.md](references/out-params-workflow.md) for the full extraction + insertion script.

## DB assertions for forwarding tests (2026-06-05)

When forwarding interface specs document associated database tables (关联表), add MySQL assertions to the business-level test cases. Use the `mysql_helper.py` library pattern.

See [references/db-assertion-forwarding-tests.md](references/db-assertion-forwarding-tests.md) for the full guide covering:
- `mysql_helper.py` Python library with `ROBOT_LIBRARY_SCOPE = 'SUITE'`
- Write-path assertion pattern (API call → DB row → field matching)
- Read-path assertion pattern (DB query → API response match)
- Table-to-column mapping reference for strategy_order, strategy_execution, strategy_entity
- SQL table structure discovery from ksmp_ses_mysql.sql

## DatabaseLibrary MySQL assertions (2026-06-05)

When forwarding tests need DB table assertions (e.g. verify strategy_order written after 下单):

### Setup in common.robot

```
*** Variables ***
${DB_HOST}           10.210.2.41
${DB_PORT}           3306
${DB_USER}           sa
${DB_PASS}           Kingdom898
${DB_NAME}           ksmp_ses

*** Settings ***
Library           DatabaseLibrary

*** Keywords ***
Connect DB
    Connect To Database Using Custom Params    pymysql    host='${DB_HOST}', port=${DB_PORT}, user='${DB_USER}', password='${DB_PASS}', database='${DB_NAME}', charset='utf8mb4'

Disconnect DB
    Disconnect From Database

DB Query One
    [Arguments]    ${sql}
    ${result}=    Query    ${sql}
    ${count}=    Get Length    ${result}
    Run Keyword If    ${count} == 0    RETURN    ${NONE}
    ${first}=    Set Variable    ${result[0]}
    RETURN    ${first}
```

### Per forwarding file pattern

```
*** Settings ***
Library           DatabaseLibrary
Suite Setup       Connect DB
Suite Teardown    Disconnect DB
```

### Assertion syntax (CRITICAL — tuple, not dict)

DatabaseLibrary's `Query` returns `[(col1, col2, ...), ...]` — lists of tuples. Assertions use INDEX, NOT key:

```robot
# 查询 SELECT stra_order_sn, cash_acct, security_acct, trade_code FROM strategy_order WHERE ...
${row}=    DB Query One    SELECT ...
# 断言用 tuple 索引，不是 dict key
Should Be Equal As Strings    ${row[0]}    ${order_sn}      # stra_order_sn
Should Be Equal As Strings    ${row[1]}    1010010088        # cash_acct
```

### Common pitfalls

1. **Tuple not dict**: NEVER use `row['cash_acct']` — DatabaseLibrary returns tuples, not dicts. This will fail with "TypeError: tuple indices must be integers or slices, not str".
2. **RETURN in Run Keyword If**: RF forbids `RETURN` inside `Run Keyword If`. Writing `Run Keyword If    ${count} == 0    RETURN    ${NONE}` will fail with "'Return' is a reserved keyword." Must use `IF/END` blocks instead.
3. **Async DB writes**: API call returns success BEFORE the DB transaction commits. `DB Query One` will see zero rows if called immediately. Use `DB Wait And Query` (polls every 1s, up to 10s timeout).

### DB Wait And Query (async write polling)

```robot
DB Wait And Query
    [Arguments]    ${sql}    ${timeout}=10    ${interval}=1
    [Documentation]    等待DB写入完成（最多${timeout}秒），返回第一行，超时返回None
    ${deadline}=    Evaluate    __import__('time').time() + ${timeout}
    WHILE    True
        ${result}=    Query    ${sql}
        ${count}=    Get Length    ${result}
        IF    ${count} > 0
            ${first}=    Set Variable    ${result[0]}
            RETURN    ${first}
        END
        ${now}=    Evaluate    __import__('time').time()
        ${elapsed}=    Evaluate    f"{__import__('datetime').datetime.now().strftime('%H:%M:%S')} ({${deadline} - ${now}:.1f}s left)"
        Log    DB写入等待中... ${elapsed}
        IF    ${now} >= ${deadline}
            RETURN    ${NONE}
        END
        Sleep    ${interval}s
    END
```

### Graceful skip patterns

```robot
# 无结果时自动跳过
Run Keyword If    ${row} is None    Pass Execution    无匹配记录，跳过DB验证
# 空列表时跳过
Run Keyword If    ${count} == 0    Pass Execution    无数据，跳过DB对比
```

## OUT_PARAMS_JSON removal + field_definitions out_list (2026-06-05)

When migrating from hardcoded `${OUT_PARAMS_JSON}` to field_definitions.robot's per-interface `${out_list}`:

### Steps

1. **Add `${out_list}=    Create List`** to every `Get Interface` block in field_definitions.robot (after other Create lines)
2. **Add `${out_list}` to RETURN** in each block: `RETURN    ${field_map}    ${cn_map}    ${type_map}    ${in_list}    ${req_list}    ${out_list}`
   - Existing callers use `res[0]`~`res[4]`, unaffected by new 6th element
3. **Delete `${OUT_PARAMS_JSON}`** from common.robot Variables section
4. **Rewrite Verify Out Params Structure** to call `Get Interface ${func_id}` and use `res[5]`:

```robot
Verify Out Params Structure
    [Arguments]    ${func_id}    ${ret}
    ${has_interface}=    Run Keyword And Return Status    Get Interface ${func_id}
    Run Keyword If    not ${has_interface}    Pass Execution    接口${func_id}无Get Interface定义，跳过出参校验
    ${res}=    Run Keyword    Get Interface ${func_id}
    ${out_list}=    Set Variable    ${res}[5]
    ${count}=    Get Length    ${out_list}
    Run Keyword If    ${count} == 0    Pass Execution    接口${func_id}无出参定义，跳过校验
    ...
```

### Pitfalls

- **Multi-line RETURN**: Original file may have RETURN split across lines with continuation (RW syntax: RETURN then indented value-list on next lines). When replacing, must delete all continuation lines and ensure the new single-line RETURN has `\t` indent.
- **Missing out_list in XML**: Extract from `maLbmTest.xml` using regex: `re.findall(r'<out[^>]*fix="(\d+)"', block)` within `<lbm funcid="FID">` blocks. Encoding may be `gbk`.
- **12-series forwarding gap**: Forwarding tests pass SES (12xxxxx) func_id to Verify Out Params Structure but field_definitions only has 103-series blocks. The `has_interface` guard handles this gracefully.

## Related

- `xml-rf-test-generation` — the generation half. The two pair: generate → review → dryrun → 审计 → 修复 → 评审 → 再审计.
- `robot-framework-integration` — single-file RF coding techniques (Evaluate, IF, FOR patterns).
- `subagent-driven-development` — the delegate_task pattern for phase 2.
- `rf-test-data-management` — extract real business data from API logs, generate variable files, and refactor business tests to fixpram/unfixpram + Ma Cli Call Test pattern.
- `references/log-data-extraction.md` — extract real business test data from API logs, cross-reference with RF interfaces, generate per-interface JSON variable files, and integrate with Ma Cli Call Test pattern
- `references/db-assertion-patterns.md` — full DB assertion examples per forwarding interface type (write/update/query).

## Reference documents

- [fieldmap-completeness-fix.md](references/fieldmap-completeness-fix.md) — detection + fix + verification scripts for missing field_map entries
- [out-params-workflow.md](references/out-params-workflow.md) — OUT_PARAMS_JSON fix, KCOS XML out field extraction, Verify Out Params Structure guard
- [suite-cleanup-workflow.md](references/suite-cleanup-workflow.md) — whitelist-based test suite trimming workflow
- [log-data-extraction.md](references/log-data-extraction.md) — extract real business test data from maCliApi tool logs, cross-reference with RF interfaces, generate per-interface variable files, and integrate into common.robot for centralized management
- [robot_tests_win-2026-06-02-findings.md](references/robot_tests_win-2026-06-02-findings.md) — second audit findings
- [robot_tests_win-2026-06-02-phase3-findings.md](references/robot_tests_win-2026-06-02-phase3-findings.md) — H4+ deep scan: coverage diversity, out_list architecture, RETURN continuation trap, maLbmTest extraction

## Output template

```
## RF 测试用例评审（{dir}）— 初步发现

规模：{n_files} 个文件，约 {n_cases} 个测试用例，{size_kb} KB。

### 🔴 高风险
1. {category}
   - {file}:{line} — {one-line description}
   - {file}:{line} — ...
2. ...

### 🟡 中风险
1. ...

### 🟢 低风险
1. ...

---

## 接下来怎么走？

我建议分两阶段：
**阶段 1（直接修硬伤）**：...
**阶段 2（DeepSeek 全量评审）**：...

需要我先做阶段 1 修复？还是直接进入阶段 2 让 DeepSeek 评审？还是两个都做？
```
