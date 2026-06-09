# RF 6.x IF / Run Keyword If Syntax Pitfalls

## IF Condition Is a Python Expression

In RF 6.x, `IF` conditions are evaluated as **Python expressions**, not Robot variable expressions.

### Wrong ❌
```robot
IF    ${msg_code} == -1
    Fail    msgcode=-1
END
```
Error: `NameError: name 'msg_code' is not defined nor importable as module`

### Correct ✅ — Use ${{}} to embed RF variables in Python expressions
```robot
IF    ${{${msg_code} == -1}}
    Fail    msgcode=-1
END
```

### Also Correct ✅ — Run Keyword If (user preferred style)
```robot
Run Keyword If    ${msg_code} == -1    Fail    msgcode=${msg_code}, msgtext=${msg_text}
```

`Run Keyword If` takes a Python expression directly — `${msg_code}` is evaluated by RF first, then passed as the condition. This is the **preferred style** for this user.

## ${{msg_code}} vs ${msg_code}

`${{msg_code}}` means "evaluate `msg_code` as a Python variable" — but `msg_code` is a Robot variable, not a Python variable. Use `${msg_code}` to reference Robot variables.

| Syntax | Meaning | Use Case |
|--------|---------|----------|
| `${var}` | Robot variable | All Robot Framework contexts |
| `${{ expr }}` | Python inline expression | Computing values, complex conditions |
| `${{msg_code}}` | Python variable named `msg_code` | **Wrong** — should be `${msg_code}` |

### Common mistake in test cases
```robot
# Wrong ❌ — ${{msg_code}} tries to use Python variable
Log    msgcode=${{msg_code}}
Should Not Be Equal As Integers    ${{msg_code}}    2101

# Correct ✅ — use ${msg_code} for Robot variables
Log    msgcode=${msg_code}
Should Not Be Equal As Integers    ${msg_code}    2101
```

## Session History

- **2026-05-25**: Fixed 130 occurrences across 4 forwarding test files (`转发_*.robot`)
