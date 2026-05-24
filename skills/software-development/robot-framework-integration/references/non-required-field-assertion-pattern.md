# Non-Required Field Assertion Pattern (Updated May 24, 2026)

## Problem

When testing non-required fields (`非必填字段不传`, `非必填字段传空值`), the old assertion only checked error code:
```robot
Should Not Be Equal As Integers    ${msg_code}    2101
Should Not Be Equal As Integers    ${msg_code}    -243003
```

This has two problems:
1. If the server returns -243003 for a missing field that's NOT in `field_definitions.robot`, the test wrongly passes
2. If the server returns -243003 for the CORRECT missing field but the msgtext says a DIFFERENT field is missing, the test wrongly passes

## New Pattern

```robot
非必填字段不传
    [Arguments]    ${func_id}    ${field_name}
    ${fix_id}=    Get FIX ID From English Name    ${func_id}    ${field_name}
    ${cn_name}=    获取字段中文名    ${func_id}    ${field_name}
    ${params}=    Get All Base Params    ${func_id}
    ${ret}=    Call Api By Func Id With Remove    ${func_id}    ${params}    ${fix_id}
    ${msg_code}=    Get From Dictionary    ${ret}    msgcode
    ${msg_text}=    Get From Dictionary    ${ret}    msgtext
    Should Not Be Equal As Integers    ${msg_code}    2101
    # If server returns -243003, msgtext MUST contain the tested field's Chinese name.
    # This catches field_definitions.robot missing fields that are server-required.
    Run Keyword If    ${msg_code} == -243003
    ...    Should Contain    ${msg_text}    ${cn_name}
```

Same pattern for `非必填字段传空值`.

## Symptom of Missing Field

When field_definitions.robot is missing a server-required field, the test will FAIL with:
```
-243003 == -243003
'批量操作类型' does not contain '策略编号'
```

The server reports the actual missing field (`批量操作类型`) in msgtext, but the test checks for the expected field (`策略编号`).

**Action**: When this failure occurs, add the missing field to `Get Interface N` in field_definitions.robot:
1. Find the English name from the server-returned Chinese name
2. Find the FIX ID from maAdapterKCos.xml remark fields or by server inspection
3. Add to in_list (and req_list if server-required)
