# Architecture: Consolidated Interface Fields (May 22, 2026)

## Problem

Per-interface field data was scattered across 5 locations:
1. `Get Params N` keywords (75, in common.robot) — en_name → fix_id
2. `Get Placeholder Map` keyword — fix_id → type-aware placeholder
3. `cn_names.py` Python module — (func_id, en_name) → cn_name
4. Test `.robot` files — required/optional classification (embedded in test names)
5. `business_keywords.robot` — interface keywords (SES only)

A single field change (e.g., `cl_strategy_no`) required updates in 4 places.

## Solution: `interface_fields.py` Python Module

Single source of truth at `C:\Python311\Lib\site-packages\MaCliApiTest\interface_fields.py`:

```python
INTERFACES = {
    "12000001": {
        "cl_strategy_no": {
            "fix_id": "60000",
            "cn_name": "客户端策略编号",
            "placeholder": "TEST_60000",
            "required": True
        },
        "trade_market": {
            "fix_id": "60005",
            "cn_name": "市场标识",
            "placeholder": "0",         # CHAR(1) type-aware
            "required": True
        },
        ...
    },
    "10388101": { ... },
    ...
}

def get_fix_id(func_id, field_name):    # en_name → fix_id
def get_cn_name(func_id, field_name):   # en_name → cn_name
def get_all_params(func_id):            # fix_id → placeholder dict
def get_field_info(func_id, field_name):# returns full dict
```

## Data Sources

| Interface | Source | Fields Included |
|-----------|--------|-----------------|
| SES (1200xxxx) | KS4_SES_策略业务接口.xml | in + out (adapter-mapped output fields needed) |
| KCOS (1030xxxx) | KCOS_27接口提取.xml | in only |
| SES types | KS4_SES_策略业务接口.docx col_type | 12 interfaces (183 entries) |
| SES required | docx 必输 column | √/X |
| KCOS required | 8 XML files with required="√/X" | all 27 interfaces |

## Type-Aware Placeholder Rules

| Column Type | Placeholder | Example |
|-------------|-------------|---------|
| INTEGER, BIGINT, SMALLINT | '1' | strategy_bsn → '1' |
| CHAR(1) | semantic (see map) | trade_market → '0' |
| VARCHAR(n) | 'TEST_fixid[:n]' | cust_id → 'TEST60004' |
| DATETIME, TIMESTAMP | '20260520' | trade_date → '20260520' |

### CHAR(1) Semantic Map
```python
char1_map = {
    'trade_market': '0', 'side': 'B', 'position_effect': 'O',
    'hedge_flag': 'S', 'order_type': '0', 'time_in_force': '0',
    'business_type': '0', 'trade_board': '0',
    'init_strategy_status': '1', 'cash_acct_type': '0',
}
```

## RF Keywords (common.robot, 7.5KB — down from 108KB)

All call Python module via Evaluate:

```robot
Get FIX ID From English Name
    [Arguments]    ${func_id}    ${field_name}    ${params}=${EMPTY}
    ${fix_id}=    Evaluate    __import__('MaCliApiTest.interface_fields', fromlist=['get_fix_id']).get_fix_id(str($func_id), str($field_name))
    [Return]    ${fix_id}

获取字段中文名
    [Arguments]    ${func_id}    ${field_name}
    ${result}=    Evaluate    __import__('MaCliApiTest.interface_fields', fromlist=['get_cn_name']).get_cn_name(str($func_id), str($field_name))
    [Return]    ${result}

Get All Base Params
    [Arguments]    ${func_id}
    ${params}=    Create Dictionary
    ... 9 protocol fields (8810-8920) ...
    ${biz_params}=    Evaluate    __import__('MaCliApiTest.interface_fields', ...).get_all_params(str($func_id))
    ${biz_keys}=    Get Dictionary Keys    ${biz_params}
    FOR    ${k}    IN    @{biz_keys}
        ${v}=    Get From Dictionary    ${biz_params}    ${k}
        Set To Dictionary    ${params}    ${k}    ${v}
    END
    [Return]    ${params}
```

## Key Design Decisions

### 1. Remove operates on unfixpram, not ${params}

User correction (May 22): `Remove From Dictionary` should happen on `${unfixpram}` (after split into fixpram/unfixpram in Call Api By Func Id), not on `${params}` before the split.

Implemented as `Call Api By Func Id With Remove` and `Call Api By Func Id With Empty` keywords.

### 2. `全部字段缺失` means unfixpram is EMPTY

User correction (May 22): `全部字段缺失` should send ONLY protocol fixed fields (8810-8920), with unfixpram = {}. Implemented via `Get Protocol Only Params`.

### 3. SES includes `<out>` fields

SES XML `<out>` fields (broker_id, source_id, entity_code, etc.) are adapter-mapped from KCOS and appear in test cases. Include them in interface_fields for SES.

### 4. Deleted artifacts

- 75 `Get Params N` keywords (common.robot)
- `Get Placeholder Map` keyword
- `cn_names.py` Python module
- `${FIELD_NAMES}` variable (was 11KB of dead JSON)

## Test Results (May 22, 2026)

**12000001_策略委托: 31 PASS / 6 FAIL**

- 8/8 必填字段缺失: PASS ✅
- 1/1 ALL_必填字段缺失: PASS ✅
- 22/28 非必填字段: PASS ✅
- 6/28 非必填字段: FAIL (-243003 == -243003) — server treats these as required, not framework bug

**781 KCOS tests: all dryrun PASS (pending authorization on 10.81.21.25:42000)**

## Regeneration Script

To rebuild `interface_fields.py` from XML/docx sources:
```python
# SES: KS4_SES_策略业务接口.xml (in+out) + KS4_SES_策略业务接口.docx (types)
# KCOS: KCOS_27接口提取.xml (in) + 8 XML files with required="√/X"
# Output: C:\Python311\Lib\site-packages\MaCliApiTest\interface_fields.py
```

## Pitfalls

1. **KCOS fields from adapter**: SES interfaces may reference fields that exist only in KCOS XML (adapter-mapped). Check KCOS 10388101 for missing SES 12000001 fields.
2. **Evaluate argument limit**: RF `Evaluate` accepts max 3 arguments. Large inline dicts fail with "expected 1 to 3 arguments, got N". Use Python module instead.
3. **`${params}` string vs dict**: When `${EMPTY}` is passed as ${params}, RF treats it as empty string. `Set To Dictionary` on a string fails. Always `Create Dictionary` first.
4. **CRLF line endings**: common.robot uses `\r\n` on Windows. Normalize to `\n` before any string operations on full file content.
