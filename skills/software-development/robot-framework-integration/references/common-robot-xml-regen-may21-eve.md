# common.robot XML Regeneration — Confirmed Working State (May 21 Evening 2026)

## Source
- XML: `E:\金证上海总部\malbmtest\MaCliApiTest\KS4_SES_策略业务接口.xml`
- 44 func IDs parsed, 4 func IDs not in XML (12009007/008/009/010 — KSMP internal)

## Current State
- **1970 tab-indented lines** in keyword bodies (0 four-space lines)
- **108,504 bytes** total file size
- **44 Get Params N keywords** each return `${field_map}` (en_name→fix_id map)
- **field_map uses REAL English names** (broker_id→10022, cust_id→60004, etc.)
- **params SETs use TEST_ prefix values** (TEST10022, TEST60004, etc.)

## Verified Working Keyword Structure

```robot
Get Params 12000001
    [Arguments]    ${params}
    ${params}=    Create Dictionary
    ${field_map}=    Create Dictionary
    Set To Dictionary    ${field_map}    broker_id    10022
    Set To Dictionary    ${field_map}    cash_acct    10025
    Set To Dictionary    ${field_map}    cust_id    60004
    Set To Dictionary    ${field_map}    cl_strategy_no    60000
    ...
    Set To Dictionary    ${params}    10022    TEST10022
    Set To Dictionary    ${params}    10025    TEST10025
    Set To Dictionary    ${params}    60004    TEST60004
    Set To Dictionary    ${params}    60000    TEST60000
    ...
    [Return]    ${field_map}

Get FIX ID From English Name
    [Arguments]    ${func_id}    ${field_name}    ${params}=${EMPTY}
    ${field_map}=    Run Keyword    Get Params ${func_id}    ${params}
    ${result}=    Get From Dictionary    ${field_map}    ${field_name}
    [Return]    ${result}

Get All Base Params
    [Arguments]    ${func_id}
    ${params}=    Create Dictionary
    Set To Dictionary    ${params}    8810    8888
    Set To Dictionary    ${params}    8811    1
    Set To Dictionary    ${params}    8812    PC
    Set To Dictionary    ${params}    8813    F
    Set To Dictionary    ${params}    8814    0
    Set To Dictionary    ${params}    8815    ${func_id}
    Set To Dictionary    ${params}    8821    101
    Set To Dictionary    ${params}    8826    0
    Set To Dictionary    ${params}    8920    ${EMPTY}
    ${field_map}=    Run Keyword    Get Params ${func_id}    ${params}
    [Return]    ${params}

获取字段中文名
    [Arguments]    ${func_id}    ${field_name}    ${params}=${EMPTY}
    ${field_map}=    Run Keyword    Get Params ${func_id}    ${params}
    ${result}=    Get From Dictionary    ${field_map}    ${field_name}
    [Return]    ${result}
```

## Key Rules (Confirmed May 21 Evening)

1. **`Get Params N` returns ONLY `${field_map}`** — returning two values causes RF to wrap as list → breaks on real execution
2. **`${params}=    Create Dictionary` inside `Get Params N`** — required to handle `${params}=${EMPTY}` passed by callers
3. **`Run Keyword Get Params ${func_id}` returns ONE value** — RF normalizes to first return value only
4. **Tab indent only** — 1970 tab lines, 0 four-space lines (verified after every write)
5. **`\r\n` line endings** — normalize before string operations, write with `newline='\n'`

## Dryrun Result
- 937 PASS / 2 FAIL (Min Test format issue, unrelated)
- File: 108,504 bytes, Tab: 1970, 4-space: 0

## XML Parsing Note
- `name="策略委托_cl_strategy_no"` → use `name.split('_', 1)[-1]` (NOT `rsplit`)
- Chinese characters before first `_` contain embedded `_` bytes in UTF-8
- `fix="60000"` → fix_id is integer string
