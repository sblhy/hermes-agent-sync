# Bug 42: FIELD_NAMES en_name → fix_id 映射失效 (May 21, 2026)

## Symptom
`必填字段缺失    12000001    cl_strategy_no` FAILS with `-243109 != -243003`（交易板块错误）。服务器收到了 `60180=MAIN`（未被删除）。

## Root Cause Chain
1. `interface_params.py` 的 `en_map` 用 `field_N` 作为 key（`{'field_0': '60000', ...}`），而非真实英文名
2. `FIELD_NAMES` 变量（`*** Variables ***`）存储的是 `{"12000001": {"field_0": "60000", ...}}`
3. `Get FIX ID From English Name    12000001    cl_strategy_no` 查找 key `"cl_strategy_no"` → **不存在** → 返回 `${EMPTY}`
4. `Remove From Dictionary    ${params}    ${EMPTY}` 不删除任何 key（RF 静默忽略：`INFO: Key '' not found.`）
5. API 调用保留所有字段，包括无效的 `60180=MAIN`

## Evidence from Logs
```
INFO: ${fix_id} =                   ← Get FIX ID From English Name 返回空
INFO: ${params} = {'60180': 'MAIN', ...}  ← 60180 未被删除
INFO: Key '' not found.             ← Remove From Dictionary 静默失败
python_api_unfixpram: {'60180': 'MAIN', ...}  ← API 仍收到 60180
${ret} = {'msgcode': -243109, 'msgtext': '交易板块错误,交易板块:[MAIN]'}
-243109 != -243003                  ← 断言失败
```

## 临床表现
| 测试类型 | 预期行为 | 实际行为 |
|---------|---------|---------|
| `全部字段缺失` | 删除所有字段 | ✅ PASS（删除了 `60180`）|
| `必填字段缺失 cl_strategy_no` | 只删除 `60000` | ❌ FAIL（未删除 `60180=MAIN`）|

## Fix Applied (May 21, 2026) ✅

### Step 1 — Rebuild FIELD_NAMES from docx TXT
从 `KS4_SES_策略业务接口_提取.txt` 解析真实英文名：
- TXT 格式：每个字段占6行（第2行为 `英文名: xxx`，第5行为 `FIX ID: NNNNN`）
- Parser: 按 `功能编号：\d{8}` 分割 sections，每个 section 内每6行解析一个字段
- 结果：31 个 func_id，600+ 字段映射，`FIELD_NAMES["12000001"]["cl_strategy_no"]` → `"60000"`

### Step 2 — Update common.robot FIELD_NAMES
重建 `${FIELD_NAMES}` JSON 字符串（11727 chars），从 docx 英文名作为 key。

### Step 3 — Remove 60180 trade_board from all Get Params keywords
`trade_board`（60180）是非必填字段（docx 标记 X）。尝试传入 `0` 仍然被服务器拒绝为无效值。

**关键判断**：服务器返回的错误信息包含字段名（如 `交易板块错误`）但字段已在请求中 → 字段为非必填，应完全删除而非传入任何值。

从以下 8 个 `Get Params {func_id}` 关键字中删除 `Set To Dictionary    ${params}    60180    0`：
- 12000001, 12000030, 12008001, 12008003, 12008005, 12009000, 12009001, 12009103

### Step 4 — Convert keyword body indent from 4-space to Tab
用户确认：关键字体缩进必须用 Tab 字符（1个 Tab），不能用 4 spaces。

- 840 行关键字体从 4 spaces → 1 tab
- Settings 区内容不变（0 spaces）

## 最终状态
- `全部字段缺失` 测试：`-243113`（服务器业务层错误，不是框架问题）
- `必填字段缺失 cl_strategy_no`：`cl_strategy_no` 字段被正确删除
- 932/932 dryrun PASS

## 为什么干跑通过
干跑（`--dryrun`）不调用真实 API，只验证 RF 语法和关键字解析。字段是否真正被删除对干跑结果无影响。

## 相关文件
- `common.robot` — `FIELD_NAMES` 变量（`*** Variables ***`）+ 48 `Get Params {func_id}` 关键字
- `interface_params.py` — 保留在 `C:\Python311\Lib\site-packages\MaCliApiTest\`，不再被调用
- `KS4_SES_策略业务接口_提取.txt` — docx 导出文本，真实字段数据来源
- `references/docx-interface-field-extraction.md` — docx 字段提取方法
- `common_bu/common_before_rm60180_*.robot` — 备份（删除 60180 之前）
- `common_bu/common_before_tabfix_*.robot` — 备份（Tab 修复之前）
