# RF 6.x Evaluate Expressions

## Variable References in Evaluate

RF 6.x Evaluate passes variables directly — do NOT use `${var}` or `${{"${var}"}}` syntax inside Evaluate.

```robot
# CORRECT — $var references the RF variable
${result}=    Evaluate    $fix in $params

# WRONG — ${var} causes NameError: name 'RF_VAR_xxx' is not defined
${result}=    Evaluate    str(${"${fix}"}) in $params
```

## Dict Key Membership Check

```robot
# CORRECT — use Python `in` operator with RF variables
${is_exists}=    Evaluate    $fix in $params
Continue For Loop If    ${is_exists}

# WRONG — Dictionary Should Contain Key does NOT support THEN/ELSE branching
${is_exists}=    Dictionary Should Contain Key    ${params}    ${fix}    THEN    Set Variable    ${True}    ELSE    Set Variable    ${False}
```

## Dict Comprehension with Filter

```robot
# CORRECT — filter by string keys in list
${fixpram}    ${unfixpram}=    Evaluate    ({k: v for k, v in $params_dict.items() if str(k) in ['8810','8811','8812','8813','8814','8815','8816','8821','8823','8826','8920']}, {k: v for k, v in $params_dict.items() if str(k) not in ['8810','8811','8812','8813','8814','8815','8816','8821','8823','8826','8920']})
```

## Avoid Intermediate Variables That Produce Logs

```robot
# WRONG — ${is_common}= Evaluate ... creates a loggable variable
${is_common}=    Evaluate    str($fix) in $skip_fixes
Log    ${is_common}    # This produces verbose output

# CORRECT — use pure expression in Continue For Loop If
Continue For Loop If    Evaluate    str($fix) in $skip_fixes
```
