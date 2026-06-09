# RF 6.x IF/END Block — Variable NameError Pitfall

## Problem

Using `IF/END` blocks in .robot files causes `NameError: name 'msg_code' is not defined` when checking dictionary values returned from keywords.

```robot
# WRONG — triggers NameError in RF 6.x
${ret}=    Call Api By Func Id    10388101    ${params}
${msg_code}=    Get From Dictionary    ${ret}    msgcode
IF    ${msg_code} == -1
    Fail    msgcode=${msg_code}, msgtext=${msg_text}
END
```

Error:
```
NameError: name 'msg_code' is not defined
```

## Root Cause

RF 6.x evaluates `IF` conditions as **Python expressions**, not RF variable expressions. `${msg_code}` inside an IF condition is treated as a bare Python variable name that doesn't exist in Python's namespace.

This is different from how `${var}` works in RF keyword arguments and control flow statements like `Run Keyword If`.

## Fix

Use single-line `Run Keyword If` instead of `IF/END`:

```robot
# CORRECT
${ret}=    Call Api By Func Id    10388101    ${params}
${msg_code}=    Get From Dictionary    ${ret}    msgcode
${msg_text}=    Get From Dictionary    ${ret}    msgtext
Run Keyword If    ${msg_code} == -1    Fail    msgcode=-243003, msgtext=${msg_text}
```

## Why `...` Continuation Doesn't Work

```robot
# WRONG — continuation line is ALSO a Python expression
Run Keyword If    ${msg_code} == -1
...    Fail    msgcode=${msg_code}, msgtext=${msg_text}
```

The `...` continuation is evaluated as a Python expression too, so `msg_code` on the continuation is still a bare Python name.

## When This Matters

Any time you need conditional Fail/Log based on a return value from a keyword:
- Checking `msgcode` after an API call
- Validating error responses
- Conditional assertions

## Applicable RF Versions

RF 6.0+ (confirmed on RF 6.1.1). Earlier versions may behave differently.

## See Also

- `references/rf-return-deprecation.md` — another RF 6.x syntax change
