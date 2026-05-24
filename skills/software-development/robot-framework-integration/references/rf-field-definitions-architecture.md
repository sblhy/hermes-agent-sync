# RF field_definitions.robot — Two-Layer Architecture (2026-05-23)

## Pattern

`field_definitions.robot` (8193 lines, 73 `Get Interface N` keywords) provides a **data-rich resource file** that is referenced by `common.robot` via `Resource field_definitions.robot`. Each `Get Interface N` keyword returns 5 lists: `${field_map}`, `${cn_map}`, `${type_map}`, `${in_list}`, `${req_list}`.

```
common.robot (small入口, 212 lines)
  └── Resource field_definitions.robot (8193 lines, 73 keywords)
        └── Get Interface 12000001 ... Get Interface 12000021
```

## Return Format (per interface keyword)

| Variable | Content |
|----------|---------|
| `${field_map}` | FIX_ID → english_name (in+out all fields) |
| `${cn_map}` | english_name → chinese_name |
| `${type_map}` | english_name → data_type (in fields only) |
| `${in_list}` | english_name list (input fields) |
| `${req_list}` | english_name list (required input fields, subset of in_list) |

## Key Convention: FIX ID Key Format

**RF uses FIX ID as dictionary key** — not English field names. Example:
```
Set To Dictionary    ${field_map}    cash_acct    10025
```
This means: field `cash_acct` has FIX ID `10025`.

## SES vs KCOS Domain Separation

- `12000001`, `12000020`, `12000021`, etc. = SES interfaces
- `10388101`, `10388102`, `10388301`, etc. = KCOS interfaces
- Same physical field can have different FIX IDs in SES vs KCOS domains
- `Get Interface 10388301` and `Get Interface 12001003` are **different interfaces** with different field sets

## Common Issues Found

### 1. `[Return]` → `RETURN` Deprecation
RF 6.x deprecates `[Return]`; use `RETURN` (uppercase). Found 127 instances:
- common.robot: 10
- business_keywords.robot: 46
- field_definitions.robot: 71

### 2. `strategy_no` Required Flag Conflict (12000021)
- SES XML / manual test case: `strategy_no` marked optional
- Server behavior: returns -243002 when missing (treats as required)
- RF fix: added `strategy_no` to `req_list` in `Get Interface 12000021`

### 3. Query Interface Field Completeness
SES query interfaces (12001003/12001004/12001005) may have fewer `in_list` fields than the KCOS→SES forwarding manual test cases expect. The forwarding test validates complete adapter mapping; the SES interface definition may be intentionally minimal.

## Files Modified (2026-05-23)

- `init.robot`: HOST 10.210.6.221 → 10.81.21.25
- `business_keywords.robot`: Tab indent, 46 `[Return]`→`RETURN`, protocol field comments
- `field_definitions.robot`: 71 `[Return]`→`RETURN`, added `Get Interface 12000020/12000021`, `strategy_no` in req_list
- `common.robot`: 10 `[Return]`→`RETURN`, `非必填字段不传/传空值` added Chinese name verification
