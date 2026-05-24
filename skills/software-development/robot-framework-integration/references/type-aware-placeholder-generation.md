# Type-Aware Placeholder Generation for MaCliApiTest

## Problem

`MaCliApiTest` server validates field value **type** and **length** strictly. Using generic `TEST_${fix_id}` placeholders causes:
- `90001 功能入参[策略编码]不是合法数值` — numeric field received string
- `1101 功能入参[市场标识]长度溢出` — short-code field value too long
- `-243002 功能入参[策略批号]不是合法数值` — wrong type

## Primary Source of Truth: Docx Column Types (May 21, 2026)

**The `KS4_SES_策略业务接口.docx` column type is the ONLY authoritative source.**
Do NOT infer types from field name patterns (`_code`/`_id` suffixes) — those conventions were wrong for this API.

The docx table columns are:
| Col index | Content |
|-----------|---------|
| 0 | Field English name |
| 1 | FIX ID (e.g. `60000`) |
| 2 | Column type (e.g. `BIGINT`, `VARCHAR(32)`, `CHAR(1)`) |
| 3 | Required (`是`/`否`) |
| 4 | FIX domain |
| 5+ | [Qstep_tag/] Description |

### Column Type → Placeholder Rules

| Docx Column Type | Placeholder Value | Example |
|------------------|-------------------|---------|
| `BIGINT`, `INTEGER`, `SMALLINT` | `'1'` | `strategy_bsn` (60170) → `'1'` |
| `CHAR(1)` | Semantic single char (see below) | `trade_market` → `'0'` |
| `VARCHAR(n)` | `f'TEST{fix_id}'[:n]` | `cust_id` (60004, 32) → `'TEST60004'` |
| `DATETIME`, `TIMESTAMP` | `'20260520'` or `'143020'` | `trade_date` → `'20260520'` |
| `DECIMAL`, `CPRICE`, `CPRICE4` | `'100.0'` or `'100.0000'` | `order_price` → `'100.0'` |

### CHAR(1) Semantic Map (from Linux base_params.yaml reference)

```python
char1_overrides = {
    'trade_market': '0',   # ← NOT 'S' — Linux base_params.yaml confirms '0'
    'side': 'B',          # Buy
    'position_effect': 'O',
    'hedge_flag': 'S',
    'order_type': '0',
    'time_in_force': '0',
    'business_type': '0',
}
```

**Critical: `trade_market='0'` not 'S'** — `interface_params.py` had `'S'` for 22 interfaces, causing `-243122 交易市场错误` on all of them. Fixed to `'0'` (May 21, 2026).

### Docx Parsing Code (zipfile+ElementTree, not python-docx)

```python
import zipfile, xml.etree.ElementTree as ET, re

docx_path = r"E:\金证上海总部\中金财富新策略执行平台\KS4_SES_策略业务接口.docx"
ns = {'w': 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'}

with zipfile.ZipFile(docx_path, 'r') as z:
    with z.open('word/document.xml') as f:
        tree = ET.parse(f)
body = tree.find('.//w:body', ns)

# Traverse body children: func_id in <w:p> paragraphs, field tables in <w:tbl> elements
# They are siblings — func_id is NOT in table cells
current_func_id = None
for child in body:
    tag = child.tag.split('}')[1] if '}' in child.tag else child.tag
    if tag == 'p':
        text = ''.join(t.text or '' for t in child.iter('{http://schemas.openxmlformats.org/wordprocessingml/2006/main}t'))
        m = re.search(r'功能编号[：:]\s*(\d{8})', text)
        if m:
            current_func_id = m.group(1)
    elif tag == 'tbl' and current_func_id:
        # Parse table rows — col[2] = column type, col[1] = FIX ID
        for row in child.iter('{http://schemas.openxmlformats.org/wordprocessingml/2006/main}tr'):
            cells = [''.join(t.text or '' for t in c.iter('{http://schemas.openxmlformats.org/wordprocessingml/2006/main}t'))
                     for c in row.iter('{http://schemas.openxmlformats.org/wordprocessingml/2006/main}tc')]
            if len(cells) >= 3:
                # cells[0]=EN, cells[1]=FIX_ID, cells[2]=type or direction
                pass
```

## v4 Test Results (May 21, 2026 — After Type-Aware Fix)

| Error | v3 count | v4 count | Change |
|-------|----------|----------|--------|
| 1101 (length) | 55 | **0** | ✅ Fixed |
| -243002 (strategy_bsn type) | ~35 | **0** | ✅ Fixed |
| -243001 (length) | 11 | **0** | ✅ Fixed |
| 90001 (strategy_code type) | 6 | **0** | ✅ Fixed |
| JSONDecodeError | >0 | **0** | ✅ Fixed |
| **PASS** | **310** | **427** | +117 |

**Total: 934 tests — 427 PASS / 507 FAIL**

### Remaining FAIL Breakdown (507 total)

| Error Code | Count | Root Cause | Fixable? |
|------------|-------|-----------|-----------|
| 2101 | 338 | 服务器未授权功能号 `12009XXX` | ❌ 联系管理员 |
| -243003 | 82 | 服务器返回 `-243003` 但 msgtext 断言格式不匹配 | ⚠️ 断言设计问题 |
| 100 | 32 | 查询接口无数据（正常行为，期望值应为100） | ⚠️ 改断言期望值 |
| -243105 | 22 | `TEST60000` 策略编号不存在 | ❌ 需真实数据 |
| 4 | 25 | `StraOrderSn=1` 无对应订单 | ❌ 需真实订单号 |
| -243104 | 5 | `strategy_code=1` 不存在 | ❌ 需真实策略编码 |
| -243122 | 1 | `trade_market='S'` 已修复为 `'0'` | ✅ 已修复待重跑 |
| 1200 | 1 | `12002005` 历史成交查询 SQL 语法错误 | ❌ 服务器bug |
| 0 | 1 | `12000999` JSON/Queue 接口未响应 | ❌ 需排查 |

**Fixable from test side: ~115** (82 断言 + 32 期望值 + 1 trade_market)
**Not fixable from test side: ~392** (服务器授权/真实数据/SQL错误)

## Confirmed Server Error Codes (May 21, 2026)

| Error Code | Meaning | Cause |
|------------|---------|-------|
| -243003 | 功能入参[X]不能为空 | Field missing — correct for required-field tests |
| -243002 | 功能入参[X]不是合法数值 | Field type invalid — value is wrong type |
| -243001 | 功能入参[X]长度溢出 | Field too long |
| 1101 | 功能入参[X]长度溢出 | Same as -243001 |
| 90001 | 功能入参[X]不是合法数值 | Same as -243002 |
| 2101 | 非授权功能号 | Server not authorized for this func_id |
| 4 | 未查到原订单 | Order not found — business logic |
| 10 | 客户订单号和订单号不能同时为空 | Business rule — both empty |
| -243105 | 无此策略 | Strategy not found |

## Key Insight: Error Code Categories

1. **Server auth failures (2101)** — Not test-framework problems
2. **Assertion format failures (191)** — `全部字段缺失` uses `Should Be Equal` on msgtext, but server returns dynamic field name. Fix: use `Should Contain`
3. **Field-length failures (66)** — `trade_market='SH'` still too long; `init_strategy_status` overflow
4. **Field-type failures (7)** — `strategy_code` should be numeric; `strategy_bsn` type wrong
5. **Business data failures (16)** — Strategy/asset account doesn't exist on server
6. **Business logic failures (4)** — Order not found, parameter combinations

## Python Helper Module Pattern

```python
# C:\Python311\Lib\site-packages\MaCliApiTest\interface_params.py
INTERFACE_PARAMS = {
    "12000001": {
        "60000": "TEST60000",
        "60004": "TEST60004",
        "60005": "SH",        # market code — 2 chars
        "60134": "60134",     # strategy_code — numeric
        "60140": "1",         # init_strategy_status — status code
        ...
    },
    ...
}

def get_params(func_id):
    return INTERFACE_PARAMS.get(str(func_id), {}).copy()
```

Used in `Get All Base Params`:
```robot
Get All Base Params
    [Arguments]    ${func_id}
    ${params}=    Evaluate
    ...    __import__('MaCliApiTest.interface_params', fromlist=['get_params']).get_params($func_id)
    Set To Dictionary    ${params}    8810    8888
    ...
    [Return]    ${params}
```

## Test Result History

| Run | PASS | FAIL | Notes |
|-----|------|------|-------|
| Initial | 304 | 628 | Empty placeholder values |
| After TEST_ prefix | 458 | 474 | Type issues remain |
| After type inference v1 | 310 | 622 | Some types still wrong |
| After type inference v2 | 310 | 622 | Same — 191 assertion format errors dominate |
