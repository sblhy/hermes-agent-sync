# common.robot State (May 21, 2026 — UPDATED after field fix)

## File Info
- **Path**: `E:\金证上海总部\中金财富新策略执行平台\KSMP_SES_接口测试\robot_tests_win\common.robot`
- **Size**: ~55,200 chars, LF-only line endings
- **Backup dir**: `common_bu/`
- **Status**: Stable — 932/932 PASS `--dryrun`

## Target Structure

```
*** Settings ***
Library           Collections
Library           MaCliApiTest
Resource          init.robot
Resource          business_keywords.robot

*** Variables ***
${HOST}           10.210.6.221
${PORT}           42000
${FIELD_NAMES}    {"12000001": {"cl_strategy_no": "60000", "cust_id": "60004", ...}, ...}  ← REAL en_names

*** Keywords ***

获取字段中文名
    [Arguments]    ${func_id}    ${field_name}
    ${inner}=    Evaluate    json.loads($FIELD_NAMES).get(str($func_id), {})
    ${result}=    Evaluate    $inner.get(str($field_name), '')
    [Return]    ${result}

Get All Base Params
    [Arguments]    ${func_id}
    ${params}=    Run Keyword    Get Params ${func_id}
    Set To Dictionary    ${params}    8810    8888
    Set To Dictionary    ${params}    8811    1
    Set To Dictionary    ${params}    8812    PC
    Set To Dictionary    ${params}    8813    F
    Set To Dictionary    ${params}    8814    0
    Set To Dictionary    ${params}    8815    ${func_id}
    Set To Dictionary    ${params}    8821    101
    Set To Dictionary    ${params}    8826    0
    Set To Dictionary    ${params}    8920    TEST8920
    [Return]    ${params}

Get FIX ID From English Name
    [Arguments]    ${func_id}    ${field_name}
    ${result}=    Evaluate    json.loads($FIELD_NAMES).get(str($func_id), {}).get(str($field_name), '')
    [Return]    ${result}

Get Params {func_id}
    # One keyword per func_id (48 total)
    # 60180 (trade_board) REMOVED from all — server rejects all values
    # param=60163 values escaped as param\\=60163

全部字段缺失 / 必填字段缺失 / 非必填字段不传 / 非必填字段传空值
    # Use Get FIX ID From English Name → Remove From Dictionary
```

## Key Patterns

1. **`${FIELD_NAMES}` in Variables + json.loads** — `${FIELD_NAMES}` is a JSON string. `Evaluate json.loads($FIELD_NAMES)` unpacks to real dict inside Evaluate.
2. **`Get Params {func_id}`** — 48 keywords, called via `Run Keyword    Get Params ${func_id}`
3. **`Set To Dictionary` values with `=`** — Escape as `param\\=value` (3 occurrences in param=60163)
4. **`trade_market='0'`** — Baked into all relevant Get Params keywords
5. **60180 (trade_board) removed** — non-required; server rejects ALL values including `'0'`; pattern: error changes from `-243003` to a specific error when field present → remove field

## Verification Commands

```bash
# Count Get Params keywords (expected: 48)
grep -c "^Get Params [0-9]" common.robot

# Verify no interface_params reference (expected: 0)
grep -c "interface_params" common.robot

# Verify json.loads pattern
grep "json.loads" common.robot | wc -l

# Verify 60180 NOT present (expected: 0)
grep -c "60180" common.robot
```
