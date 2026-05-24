# Get Params N Simplified Architecture (May 22, 2026)

## What Changed

`Get Params N` keywords no longer receive or manipulate `${params}`. They ONLY build and return `${field_map}` (English name → FIX ID mapping).

### Before (broken)
```robot
Get Params 12000001
    [Arguments]    ${params}
    ${params}=    Create Dictionary
    ${field_map}=    Create Dictionary
    Set To Dictionary    ${field_map}    broker_id    10022
    ...
    Set To Dictionary    ${params}    10022    TEST10022    # business field defaults
    ...
    [Return]    ${field_map}
```

### After (working)
```robot
Get Params 12000001
    ${field_map}=    Create Dictionary
    Set To Dictionary    ${field_map}    broker_id    10022
    ...
    [Return]    ${field_map}
```

**Key changes:**
1. Removed `[Arguments]    ${params}` from ALL 48 Get Params N keywords
2. Removed ALL `Set To Dictionary    ${params}    ...` lines (both TEST_ prefix and real values)
3. `Get FIX ID From English Name` and `获取字段中文名` call `Run Keyword    Get Params ${func_id}` WITHOUT passing `${params}`

## Get All Base Params Now Builds Business Fields

```robot
Get All Base Params
    [Arguments]    ${func_id}
    ${params}=    Create Dictionary
    Set To Dictionary    ${params}    8810    8888
    ...9 protocol fields...
    ${field_map}=    Run Keyword    Get Params ${func_id}
    ${keys}=    Get Dictionary Keys    ${field_map}
    FOR    ${k}    IN    @{keys}
        ${v}=    Get From Dictionary    ${field_map}    ${k}
        Set To Dictionary    ${params}    ${v}    TEST_${v}
    END
    [Return]    ${params}
```

Uses `Get Dictionary Keys` + FOR loop (NOT `dict.keys()` which RF can't iterate).

## Pitfalls Discovered

### P1: Batch `${params}= Create Dictionary` removal
Replacing `${params}=    Create Dictionary` across the entire file removed it from `Get All Base Params` too. Must scope replaces to only Get Params N keywords.

### P2: Regex matching only `TEST_` prefix
First regex `r'Set To Dictionary\s+\$\{params\}\s+\d+\s+TEST'` missed lines with real values (`1`, `0`, `600000`, `20260520`, `param\=60163`). Must use broader pattern: `r'Set To Dictionary\s+\$\{params\}\s+\d+'`.

### P3: Tab after `=` in variable assignment
`${field_map}=<TAB>Create Dictionary` is non-standard. Use `${field_map}=    Create Dictionary` (4 spaces after `=`).

### P4: `Run Keyword If` conditional for params init
Attempted `${params}=    Run Keyword If    '${params}' == ''    Create Dictionary    ELSE    Set Variable    ${params}` — RF can't resolve `${params}` in the condition context. Abandoned.

## Server IP
Updated: `10.210.6.221` → `10.81.21.25` (May 22, 2026)
Old IP confirmed dead (connection refused), new IP confirmed reachable (TCP 0.03s).

## Test Results (12000001, May 22)
- 30 PASS / 6 FAIL
- 2 必填 PASS (cl_strategy_no, strategy_code)
- 6 必填 FAIL (ALL/cust_id/cash_acct/channel/trade_market/strategy_param) — server behavior differences
- 28 非必填 ALL PASS
- Framework bugs resolved, remaining failures are business-layer
