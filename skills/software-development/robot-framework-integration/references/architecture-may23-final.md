# Consolidated Architecture (May 23, 2026)

## Single Source of Truth

`KS4_SES_策略业务接口.xml` (SES) + KCOS XMLs with attributes: `name`, `fix`, `type`, `required`.

Element format:
```xml
<in name="客户端策略编号_cl_strategy_no" fix="60000" required="√" type="VARCHAR(32)" value=""/>
<out name="经纪商编号_broker_id" fix="10022" required="X" type="VARCHAR(32)" value=""/>
```

## Keyword Structure

One `Get Interface N` keyword per interface, returns 5 data structures:

```robot
Get Interface 12000001
    # ALL fields (in+out) for lookup:
    ${field_map}=    Create Dictionary    # en_name → fix_id
    ${cn_map}=       Create Dictionary    # en_name → cn_name
    # IN-ONLY fields for placeholder generation:
    ${type_map}=     Create Dictionary    # fix_id → column_type
    ${in_list}=      Create List          # input field en_names
    ${req_list}=     Create List          # required field en_names
    ...
    [Return]    ${field_map}    ${cn_map}    ${type_map}    ${in_list}    ${req_list}
```

## Field Rules

| Aspect | in fields | out fields |
|--------|----------|-----------|
| field_map | yes | yes |
| cn_map | yes | yes |
| type_map | yes | no (NONE overwrites in-type) |
| in_list | yes | no |
| req_list | yes | no |
| Placeholder | generated | no |
| Test case | yes | no |

**Critical pitfall**: Same en_name in both in and out. The out element has type=NONE. If processed after in, it OVERWRITES the correct type in type_map. Fix: only in fields go into type_map/in_list/req_list.

## Placeholder Generation

```robot
Get Placeholder By Type
    [Arguments]    ${fix_id}    ${col_type}
    ${raw}=    Evaluate    '1' if str($col_type).upper() in ('INTEGER','BIGINT','SMALLINT') else '0' if str($col_type).upper().startswith('CHAR(1)') else '20260520' if str($col_type).upper() in ('DATETIME','TIMESTAMP') else '100.0' if str($col_type).upper() in ('DECIMAL','CPRICE','CPRICE4') else 'TEST_' + str($fix_id)
    ${typ_upper}=    Evaluate    str($col_type).upper()
    ${is_varchar}=    Evaluate    $typ_upper.startswith('VARCHAR(')
    ${ph}=    Run Keyword If    $is_varchar    Truncate Varchar    ${raw}    ${typ_upper}
    ...    ELSE    Set Variable    ${raw}
    [Return]    ${ph}

Truncate Varchar
    [Arguments]    ${value}    ${col_type}
    ${len_str}=    Evaluate    str($col_type).split('(')[1].split(')')[0]
    ${maxlen}=    Convert To Integer    ${len_str}
    ${result}=    Evaluate    str($value)[:${maxlen}]
    [Return]    ${result}
```

VARCHAR truncation example: trade_board VARCHAR(4) → TEST_60180 truncated to TEST.

## Run Keyword Multi-Return Pitfall

Run Keyword wraps multi-return values in a list. Must unpack by index:

```robot
${res}=    Run Keyword    Get Interface ${func_id}
${field_map}=    Set Variable    ${res}[0]
${cn_map}=    Set Variable    ${res}[1]
```

## Test Case Naming

```
{func_id}_{fix_id}_{en_name}_{cn_name}_{test_type}

12000001_60000_cl_strategy_no_客户端策略编号_缺失_必填
12000001_20055_entity_code_实体编码_不传_非必填
10388101_8920_CUACCT_CODE_资产账户_缺失_必填
```

## Assertion Standards

Required field:
```robot
Should Be Equal As Integers    ${msg_code}    -243003
Should Contain    ${msg_text}    ${cn_name}
Should Contain    ${msg_text}    不能为空
```

Non-required field (not-passed / empty):
```robot
Should Not Be Equal As Integers    ${msg_code}    2101
# If server returns -243003, msgtext MUST contain the tested field's Chinese name.
# This catches field_definitions.robot missing fields that are server-required.
Run Keyword If    ${msg_code} == -243003
...    Should Contain    ${msg_text}    ${cn_name}
```
Without 2101 check, unauthorized func_ids falsely PASS (2101 != -243003).
Without cn_name check, server-returning-wrong-field-name errors go undetected.
Without 2101 check, unauthorized func_ids falsely PASS (2101 != -243003).

## Remove on unfixpram, not on params

Field removal/set-empty happens AFTER split into fixpram/unfixpram:

```robot
Call Api By Func Id With Remove
    ...split into fixpram/unfixpram...
    Remove From Dictionary    ${unfixpram}    ${remove_fix_id}

Call Api By Func Id With Empty
    ...split into fixpram/unfixpram...
    Set To Dictionary    ${unfixpram}    ${empty_fix_id}    ${EMPTY}
```

## Data Flow

```
Get Interface N → [field_map, cn_map, type_map, in_list, req_list]
       v
Get All Base Params → 9 protocol fields + FOR in_list: type→placeholder→params
       v
Assert keyword → Call Api By Func Id With Remove/Empty → unfixpram ops → MaCliCallTest
```

## Superseded

- Get Params N keywords (75 individual) — replaced by Get Interface N
- Get Placeholder Map keyword — replaced by Get Placeholder By Type
- cn_names.py Python module — replaced by cn_map in Get Interface N
- interface_fields.py Python module — replaced by Get Interface N
- FIELD_NAMES Variables section entry — deleted
