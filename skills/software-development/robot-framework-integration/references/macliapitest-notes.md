# MaCliApiTest — Robot Framework Integration Notes

## Project Context
- **Library path**: `C:\Python311\Lib\site-packages\MaCliApiTest\` (site-packages, NOT source dir)
- **Test resources**: `E:\金证上海总部\中金财富新策略执行平台\KSMP_SES_接口测试\robot_tests_win\`
- **Test framework**: Robot Framework 6.1.1
- **Python**: 3.11

## Library Structure
- `MaCliApiTest.py` — main library class (~1500 lines); depends on `maCliApi` C extension (.pyd)
- `MaCliApiTestKeywords.py` — keyword wrapper class (26 keywords); independent of C extension
- `__init__.py` — dynamic API layer; must NOT import maCliApi at module load time
- `maCliApi.py` — low-level C extension binding (not importable without the .pyd)

## Known Working fixpram (8815=func_id)
```python
{
    "8810": "8888",   # server port
    "8811": "1",      # login type
    "8812": "PC",     # terminal type
    "8813": "F",      # flag
    "8814": "0",      # reserved
    "8815": "",       # func_id — set per call
    "8821": "101",    # channel
    "8826": "0",      # sub-channel
    "8920": ""        # custom data
}
```

## 44 Interface Func IDs (docx-confirmed field counts, May 2026)
| Func ID | Name | Fields | Required | Status |
|---------|------|--------|----------|--------|
| 12000001 | 策略委托 | 30 | 30 | ✅ |
| 12000003 | 策略撤销 | 7 | 7 | ✅ |
| 12000019 | 策略人工干预 | 6 | 6 | ✅ |
| 12000030 | 外部普通单下单 | 28 | 28 | ✅ |
| 12000998 | 策略补子单回报 | 7 | 7 | ✅ |
| 12001001 | 策略查询 | 13 | 13 | ✅ |
| 12001003 | 子委托查询 | 9 | 9 | ✅ |
| 12002003 | 历史委托查询 | 12 | 12 | ✅ |
| 12002005 | 历史成交查询 | 15 | 15 | ✅ |
| 12008001 | 策略平台委托请求 | 42 | 42 | ✅ |
| 12008002 | 策略平台委托应答 | 14 | 14 | ✅ |
| 12008003 | 策略平台撤单请求 | 19 | 19 | ✅ |
| 12000005 | 策略改单 | 18 | 13 | ✅ |
| 12000007 | 策略启停 | 8 | 4 | ✅ |
| 12000009 | 策略撤子单 | 9 | 5 | ✅ |
| 12000031 | 外部普通单撤单 | 4 | 3 | ✅ |
| 12000033 | 外部普通单应答 | 11 | 7 | ✅ |
| 12000997 | 手工发布事件 | 2 | 2 | ✅ |
| 12000999 | 行情回放 | 23 | 21 | ✅ |
| 12001004 | 委托查询 | 11 | 6 | ✅ |
| 12001005 | 成交查询 | 13 | 10 | ✅ |
| 12002001 | 历史策略查询 | 15 | 10 | ✅ |
| 12005001 | 资金账户开户 | 6 | 3 | ✅ |
| 12008004 | 策略平台撤单应答 | 14 | 7 | ✅ |
| 12008005 | 策略平台改单请求 | 21 | 15 | ✅ |
| 12008006 | 策略平台改单应答 | 13 | 6 | ✅ |
| 12008989 | 更新订单查询索引表 | 4 | 0 | ✅ |
| 12008990 | 策略平台补委托 | 35 | 14 | ✅ |
| 12008991 | 更新外部订单编号 | 4 | 0 | ✅ |
| 12008994 | T0交易母单状态推送 | 10 | 4 | ✅ |
| 12008995 | 篮子接口ACK | 24 | 9 | ✅ |
| 12008997 | 更新策略内部状态表 | 12 | 8 | ✅ |
| 12008998 | 更新strategy_entity表 | 27 | 22 | ✅ |
| 12008999 | 策略平台成交推送 | 33 | 22 | ✅ |
| 12009000 | 柜台下单委托请求 | 26 | 26 | ✅ |
| 12009001 | 柜台撤单请求 | 16 | 16 | ✅ |
| 12009002 | 柜台改单请求 | 17 | 17 | ✅ |
| 12009007 | 查询柜台委托信息 | 11 | 10 | ✅ |
| 12009008 | 查询柜台委托流水 | 11 | 10 | ✅ |
| 12009009 | 查询柜台成交流水 | 8 | 6 | ✅ |
| 12009010 | 查询柜台委托 | 8 | 7 | ✅ |
| 12009100 | T0柜台下单委托请求 | 26 | 26 | ✅ |
| 12009103 | 证券交易大约可买获取 | 13 | 13 | ✅ |
| 12009999 | 柜台成交推送 | 26 | 26 | ✅ |

**Total**: 44 interfaces, 932 test cases, 932/932 PASS `--dryrun` (May 2026)

## Key Errors Encountered and Fixed

### 0. Bare import `from maCliApi import *` inside a package → `ModuleNotFoundError`
**Symptom**: `from MaCliApiTest import MaCliApiTest` raises `ModuleNotFoundError: No module named 'maCliApi'`.
**Fix**: `from .maCliApi import *`.

### 1. `type(X) != type({})` fails on DotDict
**Fix**: `isinstance(x, str)` checks.

### 2. `__all__` missing from `__init__.py` (CRITICAL for dynamic API)
**Fix**: All dynamic API functions must be listed in `__all__`.

### 3. Name normalization mismatch
**Fix**: Return normalized names in `get_keyword_names()`; convert back in `run_keyword()`.

### 4. `Evaluate` nested dict limitation
**Fix**: Build nested dicts with `Create Dictionary` + `Set To Dictionary` iteratively.

### 5. `[Documentation]` 1-space lexer bug
**Fix**: Always use 4+ spaces after section markers.

### 6. CRLF line endings
**Fix**: `newline='\n'` when writing robot files.

### 7. `Run Keyword &{dict}` unpacks as named args
**Fix**: `Run Keyword ${dict}` (no `&`).

### 8. `business_keywords.robot` hardcoded IP instead of using `${HOST}`
**Fix**: `Resource init.robot` + use `${HOST}`/`${PORT}`.

### 9. RIDE Keyword Prefix — Chinese Keywords Need `common.` Prefix
**Fix**: `common.必填字段缺失    12000001    cl_strategy_no`.

### 10. Keyword Call Spacing — 2 Spaces Minimum
**Fix**: After any bulk edit, verify with `robot --dryrun`.

### 11. `MaCliCallTest` returns `dict` — `${ret}[1]` fails
**Fix**: `Get From Dictionary    ${ret}    msgcode`.

### 12. Keyword Body Indentation — Tab Characters (RIDE-compatible)
**Rule** (confirmed by user correction, May 2026):
- Keyword **name** line: 0 spaces
- Keyword **body** content: **Tab characters** indent (NOT spaces)
- Settings section rows: 0 spaces

### 13. RIDE vs CLI Loading Discrepancy — RF 6.1.1 `EmbeddedArguments` Regression
**Symptom**: RIDE fails with `"Embedded argument count does not match"` for keywords with spaces, but `robot --dryrun` works.
**Fix**: Patch `EmbeddedArguments.__init__`. Clear `__pycache__`. Restart RIDE.

### 14. execute_code write_file Silent Truncation
**Symptom**: `execute_code` `write_file()` silently truncates ~5000 bytes for large robot files.
**Workaround**: `open(path, 'w', encoding='utf-8', newline='\n').write()` in one call. Verify by re-reading bytes.

### 15. `全部字段缺失` Called with 1 Argument
**Fix**: Signature changed to `${func_id} ${field_name}=${EMPTY}`.

### 16. `获取字段中文名` — `Run Keyword If` Branch Variable Scoping (May 2026)
**Symptom**: `${cn}` always `${EMPTY}` even when RKI branches execute `Set Variable`.
**Fix**: RKI must be the assignment target; single RKI chain with one `${field_cn}=`.

### 17. `获取字段中文名` — Multiple `${field_cn}=` Assignments Overwrite Each Other (May 2026)
**Symptom**: First call returns correct value, subsequent calls return `None`.
**Root cause**: One `${field_cn}=` per func_id group — each overwrites the previous.
**Fix**: All branches in ONE RKI chain with single `${field_cn}=` at top.

### 18. `获取字段中文名` Must Be Rebuilt When `Get Base Params` Fields Change
When correcting field sets in `Get Base Params`, the `获取字段中文名` lookup must also be regenerated.

### 19. common.robot Partial Rebuild — Target Interface Block Goes Missing
**Fix**: After any rebuild, verify all `Get Base Params XXXXXX` keywords exist. If missing, do a complete rebuild.

### 20. Real Run Failures — Field Metadata vs Server Reality (May 2026)
| Pattern | Root Cause |
|---------|------------|
| `-243003 == -243003` on non-required fields | Server treats docx-optional fields as required |
| `2101 != -243003` | Server returns `2101` (unsupported field) |

### 21. `Create Server Dict` Missing `ssl=0` Key (May 2026 — current session)
**Symptom**: All 932 tests fail with `JSONDecodeError: Expecting value: line 1 column 1 (char 0)`. `robot --dryrun` passes. TCP connects to `10.210.6.221:42000` in 0.04s but server returns empty response.

**Root cause**: `business_keywords.robot`'s `Create Server Dict` only set `ip` and `port`. Without explicit `ssl=0`, the .ini default may enable SSL. Server rejects/ignores SSL-wrapped requests.

**Fix**:
```robot
Create Server Dict
    ${server}=    Create Dictionary
    Set To Dictionary    ${server}    ip    ${HOST}
    Set To Dictionary    ${server}    port    ${PORT}
    Set To Dictionary    ${server}    ssl    0
    [Return]    ${server}
```

**Debug**: `python_api_server: {'ip': ..., 'port': ..., 'ssl': 0}` in output confirms ssl is passed. If absent, it won't appear.

### 22. `api_server.py` Missing — Tests Use DLL Directly (May 2026 — current session)
**Current state**: `api_server.py` (Flask, port 5001) was lost. `ma_cli_http_api.robot` also gone. Tests call `common.Call Api By Func Id` → `MaCliApiTest.MaCliCallTest()` (C++ DLL) → `10.210.6.221:42000` directly. No HTTP layer.

**Actual run failure**: All 932 fail with `JSONDecodeError`. TCP connects (0.04s). Server returns empty. This is a **backend service issue**, not test code.

**If HTTP layer is needed** (remote/distributed testing), recreate `api_server.py` + `ma_cli_http_api.robot`:
```python
# api_server.py (Flask, port 5001)
from flask import Flask, request, jsonify
from MaCliApiTest import MaCliApiTest
app = Flask(__name__)
api = MaCliApiTest()
@app.route('/api/MaCliCallTest', methods=['POST'])
def call_test():
    data = request.json
    server = data.get('server', {'ip': '10.210.6.221', 'port': 42000, 'ssl': 0})
    ret = api.MaCliCallTest(server, data['func_id'], data['params'], '', 'B', 'B')
    return jsonify(ret)
```

**Backend connectivity checklist**: (1) VPN to `10.210.6.221:42000`, (2) server service running, (3) `ssl=0` in `Create Server Dict`.

## Files Modified (May 2026)

| File | Change |
|------|--------|
| `MaCliApiTest.py` | 22 `type != type({})` → `isinstance(x, str)`; bare import → relative import |
| `MaCliApiTestKeywords.py` | Added `convert_field_names_to_numeric_ids` method |
| `__init__.py` | Full dynamic API with `_to_robot_name()`, `__all__` fix, lazy import |
| `business_keywords.robot` | `Resource init.robot`; `${HOST}`/`${PORT}`; **ssl=0 added**; Tab indentation |
| `common.robot` | **`获取字段中文名` rebuilt** (single RKI chain); all 4 `${ret}[1]` → `Get From Dictionary`; `Get Base Params` complete field sets; **`Get FIX ID From English Name` rebuilt** (Bug 26 fix); all 44 interfaces updated to FIX ID as key |
| All 44 test `.robot` files | `common.` prefix; proper 2-space keyword/arg separation |

## FIELD_NAMES en_name→fix_id Resolution (May 21, 2026)

**Problem**: `${FIELD_NAMES}` stored in `*** Variables ***` section uses `{..., "field_0": "10022", "field_1": "10025", ...}` (field_0/field_1 indices). `获取字段中文名` and `Get FIX ID From English Name` receive real English names like `cl_strategy_no` but the FIELD_NAMES map only has `field_0/field_1` — so both keywords return empty string.

**Root cause**: `FIELD_NAMES` was populated from `interface_params.py`'s Python dict keys (which are positional indices `field_0/field_1/...`), not from docx English names.

**Fix**: Re-extract `FIELD_NAMES` from `KS4_SES_策略业务接口_提取.txt` (docx exported text). TXT format is 6 lines per field:
```
中文名: 客户端策略编号
英文名: cl_strategy_no
TYPE: VARCHAR(64)
必填: √ (必填)
FIX ID: 60000

```
Parser: for each func_id section, parse 6-line blocks → extract `英文名` as key, `FIX ID` as value.

**Result**: 31 func_ids covered, 600+ fields mapped. `${FIELD_NAMES}["12000001"]["cl_strategy_no"]` → `"60000"`.

**Confirmed-working pattern for keyword lookup**:
```robot
*** Variables ***
${FIELD_NAMES}    {"12000001": {"cl_strategy_no": "60000", "cust_id": "60004", ...}, ...}

*** Keywords ***
Get FIX ID From English Name
    [Arguments]    ${func_id}    ${field_name}
    ${result}=    Evaluate    json.loads($FIELD_NAMES).get(str($func_id), {}).get(str($field_name), '')
    [Return]    ${result}

获取字段中文名
    [Arguments]    ${func_id}    ${field_name}
    ${inner}=    Evaluate    json.loads($FIELD_NAMES).get(str($func_id), {})
    ${result}=    Evaluate    $inner.get(str($field_name), '')
    [Return]    ${result}
```

**Key insight**: `${FIELD_NAMES}` stored in Variables section is a JSON string. `Evaluate json.loads($FIELD_NAMES)` unpacks it to a real Python dict inside the Evaluate call.

**May 21 migration — interface_params.py → RF keywords (COMPLETED)**:
- `common.robot` now defines 48 `Get Params {func_id}` keywords (lines 147–1019)
- `Get All Base Params` calls `Run Keyword Get Params ${func_id}` — no more `Evaluate __import__`
- `interface_params` string does NOT appear anywhere in `common.robot` (verified by grep)
- 10-file dryrun: 10/10 files PASS (180 tests, 0 FAIL) across 12000001/03/05/07/09/19/30/31/33/00997
- `interface_params.py` kept at `C:\Python311\Lib\site-packages\MaCliApiTest\` but is no longer called

### Bug 42 Complete Resolution — `trade_board` (60180) Removed (May 21, 2026)

**Symptom**: `-243109 交易板块错误` even after changing `60180='MAIN'` → `60180='0'`.

**Two-part fix applied**:

1. **`interface_params.py`** — changed all 8 occurrences of `"60180": "MAIN"` → `"60180": "0"`
2. **`common.robot`** — removed all 8 `Set To Dictionary    ${params}    60180    0` from `Get Params {func_id}` keywords

**Why '0' also failed**: `trade_board` (60180) is a **non-required** field (marked X in docx). Server accepts only the case where the field is completely absent — any literal value (including `'0'`) is rejected as invalid enum.

**Rule**: When server error is `交易板块错误` and field IS present in API request (`python_api_unfixpram: {..., '60180': '0'}`), but server still rejects it → field is non-required → remove field entirely from request.

**Final state**: 60180 absent from all `Get Params {func_id}` keywords across 8 affected interfaces (12000001/12000030/12008001/12008003/12008005/12009000/12009001/12009103). `全部字段缺失` tests now return `-243113` (new server error, confirms field removal took effect).

## Critical Bug Found May 20 Afternoon — fixpram/unfixpram Split

**Bug 32 (critical): Duplicate `Call Api By Func Id` — common.robot vs business_keywords.robot**

Tests call `common.Call Api By Func Id` (BROKEN: all fields in fixpram, unfixpram=${EMPTY}).
This was NEVER fixed because the fix was applied to `business_keywords.robot`'s `业务接口调用` (never called).
`business_keywords.robot`'s `业务接口调用` does correct fixpram/unfixpram split.
Tests use `common.Call Api By Func Id`, NOT `业务接口调用`.

**Fix**: Apply the SAME fixpram/unfixpram split to `common.robot`'s `Call Api By Func Id`.

**Bug 33**: `Evaluate str($k).startswith('8')` returns string `'True'`/`'False'`. In RF, non-empty strings are truthy — `'False'` is truthy! So `not 'False'` = True always fires. Use two `Run Keyword If` in same FOR loop — verified working.

**Bug 34**: DLL separates fixpram (8xxx protocol fields) and unfixpram (business fields). ALL business fields must go in unfixpram.

**After Bug 32 fix**: 0 JSONDecodeError → 304/932 PASS (backend business logic mismatches remain).

## Diagnostic Commands

Dryrun all robot files:
```bash
robot --dryrun --log NONE --report NONE --output NONE /path/to/tests.robot
```

## Key Files Reference
- `references/docx-interface-field-extraction.md` — Extracting interface field definitions from `KS4_SES_策略业务接口.docx`
- `references/test-results-analysis.md` — Test result analysis methodology
- `references/new-interfaces-field-data.md` — All 44 interfaces with field data (EN/CN/FIX ID/required), confirmed May 2026
- `scripts/verify_robot_indent.py` — Indent verification script
- `C:\Python311\Lib\site-packages\robot\running\arguments\embedded.py` — RF 6.1.1 EmbeddedArguments patch
- `C:\Python311\Lib\site-packages\robotide/` — RIDE patches