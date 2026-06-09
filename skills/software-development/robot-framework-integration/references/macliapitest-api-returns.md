# MaCliApiTest API Return Structure

## API Return Format

MaCliApiTest API returns a `DotDict` (Robot Framework dict subclass) with structure:
```python
{'msgcode': N, 'body': [...]}
```

**Critical: There is no top-level `msgtext` field.**

## Impact on Required-Field Deletion Tests

When testing required-field deletion:
- **Expected**: API returns `msgcode=-243003` (required field missing)
- **If `msgcode=0` (success)**: The deleted field is **NOT required** for that interface
- **If error `msgcode`**: The error is in the `msgcode` value, not in `msgtext`

## msgtext Location

The `msgtext` field may be:
1. Inside `body` entries as a nested field
2. Missing entirely when `msgcode=0`
3. Present in a different response format

## Test Case Pattern for Required-Field Tests

```robot
*** Test Cases ***
Delete Required Field Test
    ${params}=    Get All Base Params    ${func_id}
    ${ret}=    Call Api By Func Id With Remove    ${func_id}    ${params}    ${fix_id}
    ${msg_code}=    Get From Dictionary    ${ret}    msgcode
    # No msgtext assertion when msgcode=0
    Run Keyword If    ${msg_code} != -243003    Fail    Expected -243003 but got ${msg_code}
```

## Common Return Codes

| msgcode | Meaning |
|---------|---------|
| 0 | Success (field is NOT required) |
| -243003 | Required field missing |
| -243104 | Strategy code not found |
| -243109 | Trading board error |

## STKBD (625) Valid Values

CHAR(2) field valid values: `00`, `10` (not `SH`, `XX`, etc.)
