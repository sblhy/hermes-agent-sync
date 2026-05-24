# Test Data Migration: Python Module → RF Keywords

## Context (May 21, 2026)

`interface_params.py` (site-packages/MaCliApiTest/) contained 48 interfaces × ~681 fields as a Python dict. `Get All Base Params` in `common.robot` called it via:

```robot
${params}=    Evaluate    __import__('MaCliApiTest.interface_params', fromlist=['get_params']).get_params($func_id)
```

**Problems**:
1. Data invisible — computed dict not visible in any file
2. Required Python knowledge to modify
3. `Evaluate __import__` pattern is fragile and hard to debug
4. No way to inspect data without running Python

**Migration goal**: Store data directly in `common.robot` as RF keywords. Non-Python-users can read and edit test data.

## Migration: Key Design Decisions

### Decision 1: Keywords (not Variables)
Store as `*** Keywords ***` not `*** Variables ***`.

Rationale: Keywords can contain logic (loops, conditionals, override variants). Variables are static. The user can add `Get Params With Custom Override 12000001` variants if needed.

### Decision 2: `Get Params N` (not `Get Base Params N`)
Old pattern: `Get Base Params 12000001 [Arguments] ${params}` — caller passes a dict, keyword adds fields to it.

New pattern: `Get Params 12000001` — no arguments, returns complete dict.

The old pattern required passing `${params}` as a reference. The new pattern is self-contained.

### Decision 3: `Get All Base Params` as thin dispatcher
```robot
Get All Base Params
    [Arguments]    ${func_id}
    ${params}=    Run Keyword    Get Params ${func_id}
    Set To Dictionary    ${params}    8810    8888
    Set To Dictionary    ${params}    8811    1
    ...  (7 protocol fixed fields + 8920)
    [Return]    ${params}
```

This preserves the protocol fixed fields (8810/8811/8812/...) that were always added by the old `interface_params.py` AND the `Get All Base Params` keyword.

### Decision 4: `interface_params.py` retained
Not deleted. Still at `C:\Python311\Lib\site-packages\MaCliApiTest\interface_params.py`. Can be used as reference for future data changes.

## Common.robot Structure After Migration

```
Lines 1-100:    Settings / Variables / core keywords (全部字段缺失, 必填字段缺失, etc.)
Lines 102-114:  Get All Base Params (14 lines — thin dispatcher)
Lines 117-143:  Utilities (Call Api By Func Id, Get FIX ID From English Name, 获取字段中文名)
Lines 147-1019: 48 Get Params {func_id} keywords
```

## Key Properties

| Property | Value |
|----------|-------|
| Total lines | 1019 |
| Get Params keywords | 48 |
| Old Get Base Params keywords | 44 (deleted) |
| Missing interfaces added | 4 (12000030, 12001004, 12001005, 12008003) |

## Parsing interface_params.py

The module has this structure:
```python
INTERFACE_PARAMS = {
    "12000001": {
        "10022": "TEST10022",
        "10025": "TEST10025",
        ...
    },
    ...
}
```

Regex to extract:
```python
interface_blocks = re.findall(r'"(\d+)":\s*\{([^}]+)\}', py_content, re.DOTALL)
all_data = {fid: dict(re.findall(r'"(\d+)":\s*"([^"]*)"', fs))
             for fid, fs in interface_blocks}
```

## Generating New Keywords

```python
def generate_keyword(func_id, fields):
    lines = [f"Get Params {func_id}", "    ${params}=    Create Dictionary"]
    for fix_id in sorted(fields.keys()):
        lines.append(f"    Set To Dictionary    ${{params}}    {fix_id}    {fields[fix_id]}")
    lines.append("    [Return]    ${params}")
    return '\n'.join(lines)
```

Sorted by fix_id for consistency and easier diff comparison when data changes.

## Type-Aware Placeholders

Already baked into `interface_params.py` (v4, May 21, 2026):
- BIGINT/INTEGER/SMALLINT → `'1'`
- CHAR(1) → semantic (`'0'` for trade_market, `'B'` for side, etc.)
- VARCHAR(n) → `f'TEST{fix_id}'[:n]`
- DATETIME → `'20260520'`
- DECIMAL/CPRICE → `'100.0'`

## `trade_market` Fix

In v3: `trade_market='S'` (wrong — 'S' is not a valid market code)
In v4 (May 21): `trade_market='0'` (confirmed correct from Linux base_params.yaml)

The new RF keywords reflect the v4 values.

## Verification

After migration, verify:
```python
import re
with open(common_path) as f:
    content = f.read()

kw_matches = re.findall(r'^Get Params \d+$', content, re.MULTILINE)
print(f"Get Params keywords: {len(kw_matches)}")  # should be 48

# Check trade_market in 12000001
m = re.search(r'Get Params 12000001.*?(?=^Get Params|\Z)', content, re.DOTALL | re.MULTILINE)
if m and '60005    0' in m.group(0):
    print("trade_market=0 confirmed")
```
