# Robot Framework 6.x Control Structure Syntax

## IF/END Syntax

**Error:** `Resolving variable '${{msg_code}}' failed: NameError: name 'msg_code' is not defined`

**Root cause:** RF 6.x `IF` conditions are Python expressions, not RF variable expressions.

| Pattern | Meaning | Correct? |
|---------|---------|----------|
| `IF    ${var} == value` | ❌ RF variable in Python expr context | No |
| `IF    ${{${var} == value}}` | ✅ Outer `${{}}` = Python expr, inner `${}` = RF variable | Yes |
| `IF    ${{42 == 42}}` | ✅ Pure Python literal expression | Yes |

**Why `${var}` alone fails:** When RF parses `IF    ${msg_code} == -1`, it tries to evaluate `${msg_code}` as a Python variable name inside the `${{}}` wrapper — but the variable name presented to Python is the literal string "msg_code", not its value.

**Why `${{${var} == value}}` works:** RF first resolves `${msg_code}` to its value (e.g., `-243003`), then the Python expression `-243003 == -1` evaluates correctly.

## Same pattern for other control structures

| Structure | Correct syntax |
|-----------|----------------|
| `IF` | `IF    ${{${msg_code} == -1}}` |
| `ELIF` | `ELIF    ${{${msg_code} == -243003}}` |
| `WHILE` | `WHILE    ${{${count} < 10}}` |
| `FOR` | `FOR    ${item}    IN    @{list}` (FOR is different — item is RF var) |

## Quick diagnostic

```robot
# Wrong — will throw NameError:
IF    ${msg_code} == -1
    Fail    msg
END

# Correct:
IF    ${{${msg_code} == -1}}
    Fail    msg
END
```

## Other RF 6.x control flow notes

- `FOR ... END` (not `FOR ... END`) for multi-line for loops
- `WHILE ... END` for while loops
- `TRY ... EXCEPT ... FINALLY ... END` for exception handling
- No colon suffix like in some older RF versions
