# KCOS→KSMP Forwarding Adapter — RF Test Patterns

## API Return Structure

KCOS/SES API returns: `{'msgcode': N, 'body': [...]}`
- **NO** `msgtext` at top level — `msgtext` is inside `body[0]` or absent
- Error responses typically have `msgcode != 0`

```robot
# CORRECT — access msgcode at top level
${msg_code}=    Get From Dictionary    ${ret}    msgcode
${msg_text}=    Get From Dictionary    ${ret}    msgtext    # May not exist!

# WRONG — expecting msgtext at top level when it's actually inside body
${msg_text}=    Get From Dictionary    ${ret}    msgtext
```

## Get All Base Params — Field Override Semantics

`Get Common Params` returns fixed fields (8826=0, 8920=真实账户, etc.).
`Get All Base Params` merges fixed + business fields.

**Problem:** Business fields with same FIX ID as fixed fields get OVERWRITTEN with placeholder values (TEST_xxx).

**Fix:** Check if key already exists before adding:

```robot
FOR    ${en}    IN    @{in_list}
    ${fix}=    Get From Dictionary    ${field_map}    ${en}
    ${is_exists}=    Evaluate    $fix in $params
    Continue For Loop If    ${is_exists}    # Skip if already set by Get Common Params
    ${typ}=    Get From Dictionary    ${type_map}    ${fix}
    ${ph}=    Get Placeholder By Type    ${fix}    ${typ}
    Set To Dictionary    ${params}    ${fix}    ${ph}
END
```

## Fixed Input Field Override Problem

If `Get All Base Params` overwrites fixed fields:
- 8826 → TEST_8820 instead of 0 → causes `1101: 功能入参[子系统编号]长度溢出`
- 8920 → TEST_8920 instead of 真实账户 → causes length overflow

**Prevention:** The `Evaluate $fix in $params` check prevents overwriting keys already set by `Get Common Params`.

## KCOS→KSMP Field Mapping (10388101 example)

| KCOS FIX | KCOS Name | KSMP FIX | KSMP Name |
|----------|-----------|----------|-----------|
| 9101 | 属性代码 | 60134 | 策略编码 |
| 8920 | 资产账户 | 10025 | 资金账户 |
| 8826 | 账户类型 | 60173 | 资金账号类型 |

## 9101 Special Case — Not a Required Field

- Deleting 9101 from params → API returns msgcode=0 (success)
- 9101=0 maps to 60134=0 (外部普通单)
- KCOS forwarding adapter handles 9101 internally — no validation error
- Test expecting -243003 after deleting 9101 will FAIL (returns 0 instead)
