# Log Data Extraction for RF Test Variables (2026-06-08)

Extract real business test data from `maCliApi` API tool logs, cross-reference with RF test interfaces, generate per-interface variable files, and integrate into `common.robot` for centralized management.

## Trigger phrases

提取入参 / 补充真实数据 / 从日志提取 / 测试变量数据 / JSON变量 / 多组参数 / 多场景

## Source

- Log file: `E:\金证上海总部\malbmtest\MaCliApiTest\maCliApi0000.log`
- Encoding: `gbk`
- Format: multi-line — request data on line after `sync call begin`

## Log format

```
[timestamp] sync call begin:send request msg success, funcid:10388101, msgid:..., size:N, handle:...
[timestamp] 00000...03706{"8810":"108710000401","8811":"1",...,"48":"600519","44":"12.50",...}
[timestamp] 00000...03706{"t0":[{"8817":"0","8819":"业务请求已接受"}],"t1":[{...}]}
[timestamp] sync call end:receive answer msg success, funcid:10388101, ...
```

- Line 1: `sync call begin` — contains funcid
- Line 2: Request data — `03706{...}` with `"8810"` key = request
- Line 3: Response data — `03706{...}` with `"t0"` key = response
- Line 4: `sync call end`

## Extraction script pattern

```python
import re, json

FIXED = {'8810','8811','8812','8813','8815','8821','8826','8920','8902','8899','8901','8911'}
log_requests = {}
pending_fid = None

for line in lines:
    if 'sync call begin' in line and 'funcid:' in line:
        m = re.search(r'funcid:(\d+)', line)
        if m:
            pending_fid = m.group(1)
            # Try same-line JSON first
            rm = re.search(r'03706(\{.*\})\s*$', line)
            if rm:
                req = json.loads(rm.group(1))
                biz = {k:v for k,v in req.items() if k not in FIXED}
                log_requests.setdefault(pending_fid, []).append(biz)
        continue
    
    # Cross-line: next line with 03706 and 8810
    dm = re.search(r'03706(\{.*\})', line)
    if dm and pending_fid:
        data = json.loads(dm.group(1))
        if '8810' in data:
            biz = {k:v for k,v in data.items() if k not in FIXED}
            log_requests.setdefault(pending_fid, []).append(biz)
```

## Variable file format (JSON strings, one per scenario group)

```robot
# test_data/10388101_策略委托(柜台)_test_data.robot

*** Variables ***
# ===== 组1_正常委托_深圳 =====
${BIZ_10388101_1}    {"207":1,"38":100,"40":100,"44":12.5,"448":"A100022290","48":"000001","625":0,"8827":8110,"8842":500,"8970":1,"9101":0}

# ===== 组2_正常委托_上海 =====
${BIZ_10388101_2}    {"207":1,"38":200,"40":100,"44":9.35,"448":"E510000401","48":"600000","625":1,"8827":8110,"8842":1000,"8970":1,"9101":0}
```

### Critical: numeric fields MUST be unquoted

The `MaCliCallTest` method dispatches by Python type:
- `str` → `cli.maCli_SetValueS()` (string)
- `int` → `cli.maCli_SetValueN()` (numeric)
- `float` → `cli.maCli_SetValueD()` (double)

Numeric FIX fields (38, 40, 44, 207, 625, 8842, 8827, etc.) MUST be unquoted:
```json
{"38":100, "44":12.5}   // ✅ correct
{"38":"100", "44":"12.50"}  // ❌ wrong — treated as string
```

### Common fixed params (shared across all interfaces)

```robot
# test_data/__init__.robot
${FIX_COMMON}    {"8810":"108710000401","8811":"1","8812":"PC;IIP=183.233.230.227","8813":"F","8821":"1087","8826":"3","8920":"108780000401","8902":"108710000401"}
```

## Keyword layer (business_keywords.robot)

```robot
Get 10388101 Fix Params
    ${fixpram}=    Evaluate    json.loads('''${FIX_COMMON}''')    json
    Set To Dictionary    ${fixpram}    8815    10388101
    RETURN    ${fixpram}

Get 10388101 Biz Params
    [Arguments]    ${group}=1
    ${biz_json}=    Set Variable    ${BIZ_10388101_${group}}
    ${biz}=    Evaluate    json.loads('''${biz_json}''')    json
    RETURN    ${biz}
```

## Business test file pattern

```robot
*** Test Cases ***
10388101_策略委托_正常委托_深圳
    [Documentation]    场景: 组1_正常委托_深圳
    [Tags]    business    positive    scenario1
    ${fixpram}=    Get 10388101 Fix Params
    ${unfixpram}=    Get 10388101 Biz Params    1
    ${server}=    common.Create Server Dict
    ${ret}=    Ma Cli Call Test    ${server}    10388101    ${fixpram}    ${unfixpram}    B    B

10388101_策略委托_缺少委托数量
    [Documentation]    必填字段缺失时接口应拒绝
    [Tags]    business    negative
    ${fixpram}=    Get 10388101 Fix Params
    ${unfixpram}=    Get 10388101 Biz Params    1
    Remove From Dictionary    ${unfixpram}    38
    ${ret}=    Ma Cli Call Test    ${server}    10388101    ${fixpram}    ${unfixpram}    B    B
```

## 🟡 Medium risk audit: functype mismatch

**Query interfaces** (10303xxx, 10309xxx, 10321xxx, 10322xxx, 10323xxx) must use `functype=Q`:
```robot
Ma Cli Call Test    ${server}    10303001    ${fixpram}    ${unfixpram}    B    Q
```

**Business interfaces** (10301xxx, 10302xxx, 10305xxx, 10388xxx) use `functype=B`:
```robot
Ma Cli Call Test    ${server}    10388101    ${fixpram}    ${unfixpram}    B    B
```

Audit script:
```python
QUERY_IDS = {'10303', '10309', '10321', '10322', '10323'}  # prefix match
for f in test_files:
    fid = f.split('_')[0]
    expected = 'Q' if any(fid.startswith(p) for p in QUERY_IDS) else 'B'
    # Check all Ma Cli Call Test lines in file
```

## 🟡 Medium risk audit: JSON number types

All JSON values for numeric FIX fields must be unquoted. Audit script:
```python
import json
NUMERIC_FIX = {'38','40','44','207','625','8842','8827','8970','8826','8983','8984','9082','9086'}

for line in lines:
    m = re.match(r'\$\{BIZ_\d+_\d+\}\s+(\{.*\})', line)
    if m:
        data = json.loads(m.group(1))
        for key in NUMERIC_FIX:
            if key in data and isinstance(data[key], str):
                print(f"  ⚠ {key}={data[key]} is str, should be int/float")
```

## Pitfalls

1. **Log rotation**: The `maCliApi0000.log` file is rotated by the API tool. A 3.7MB rich log became 88KB between reads. Always extract immediately; cache the data in variable files.
2. **Encoding**: Log uses `gbk` encoding. Always open with `encoding='gbk', errors='ignore'`.
3. **Multi-line data**: Request JSON may be on the same line as `sync call begin` OR the next line. Check both.
4. **Cross-interface variable collision**: When importing multiple test_data files into `common.robot`, shared variable names (FIX_8810 etc.) cause RF warnings. Solution: one `__init__.robot` for common FIX params, per-interface files only have BIZ_* variables.
5. **Backward compatibility**: Keep `${BIZ_fid_FIXID}` (no group suffix) pointing to group 1 so existing code doesn't break.
