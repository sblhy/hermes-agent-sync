# KCOS/KSMP Robot Framework Common Keywords Reference

## Fixpram/Unfixpram Splitting Logic

**Problem**: Old code used `str(k).startswith('8')` to split fields into fixpram vs unfixpram. This incorrectly routes business fields like `8992`, `8920` (which start with '8') into fixpram.

**Correct approach**: Use an explicit whitelist of common (fixed) field FIX IDs:
```
8810, 8811, 8812, 8813, 8814, 8815, 8816, 8821, 8823, 8826, 8920
```

**Applies to**:
- `Call Api By Func Id`
- `Call Api By Func Id With Remove`
- `Call Api By Func Id With Empty`

## Get Placeholder By Type

Generates placeholder values based on column type:
- `INTEGER/BIGINT/SMALLINT` → `1`
- `CHAR(1)` → `0`
- `CHAR(n)` → `X` repeated n times (use `Get Char Placeholder`)
- `VARCHAR(n)` → `TEST_fix_id` truncated to n chars
- `DATETIME/TIMESTAMP` → `20260520`
- `DECIMAL/CPRICE/CPRICE4` → `100.0`
- Default → `TEST_${fix_id}`

## STKBD/交易板块 Field Validation Issue

The field STKBD (FIX 625, CHAR(2)) represents a transaction board/market code. Valid values are real exchange codes like SH, SZ, not arbitrary XX.

- `Get Char Placeholder` produces XX for CHAR(2) — this FAILS business validation
- The solution is to hardcode known-valid values for business-validated fields in `Get Placeholder By Type`:

```robot
${fixed_values}=    Create Dictionary
Set To Dictionary    ${fixed_values}    625    SH    # 交易板块 STKBD
Set To Dictionary    ${fixed_values}    207    0      # 交易所 EXCHANGE
Set To Dictionary    ${fixed_values}    8826    0     # 账户类型 CUACCT_TYPE
Set To Dictionary    ${fixed_values}    40    0       # 业务活动
Set To Dictionary    ${fixed_values}    70    1       # 约定号
Set To Dictionary    ${fixed_values}    9148    0
Set To Dictionary    ${fixed_values}    60003    0
Set To Dictionary    ${fixed_values}    60005    0
Set To Dictionary    ${fixed_values}    60173    0
```

**Known failing test pattern**: Deleting a field that is NOT actually required returns 0/success instead of -243003. Example: deleting field 9101 from 10388101 returned 0, indicating 9101 is not a required field for that interface.

## Get All Base Params

Combines fixed params from `Get Common Params` with business params from `Get Interface N`.

**IMPORTANT - Must skip common fields**: The FOR loop that populates params from `Get Interface N` MUST skip fields in the common list (8810, 8811, 8812, 8813, 8814, 8815, 8816, 8821, 8823, 8826, 8920). Otherwise business fields with overlapping FIX IDs get overwritten by generic placeholders from `Get Interface N`.

Example: 8920 is both a common field AND a business field in some interfaces. Get Common Params provides the correct value (e.g. 1010010088). Get Interface N would provide a placeholder (e.g. TEST_8920). Must skip 8920 in the FOR loop to preserve the correct common value.

## RF Evaluate Variable Syntax

**Correct**: `str($var)` — RF variable substituted directly into Python expression
**Wrong**: `str(${"${var}"})` — nested braces create invalid syntax

## RF Evaluate Logging / Intermediate Variable Spam

Robot Framework logs every `${var}= Evaluate ...` assignment as INFO. In FOR loops this creates spam.

**Solution**: Use Python multi-value Evaluate to replace FOR loops that do simple filtering/dict-building:

```robot
# BAD - each ${is_common} prints INFO every loop iteration
FOR    ${k}    ${v}    IN    &{params_dict}
    ${is_common}=    Evaluate    str($k) in $common_fixes
    IF    ${is_common}
        Set To Dictionary    ${fixpram}    ${k}    ${v}
    ELSE
        Set To Dictionary    ${unfixpram}    ${k}    ${v}
    END
END

# GOOD - one-line Evaluate, no intermediate variable spam
${fixpram}    ${unfixpram}=    Evaluate    (
    {k: v for k, v in $params_dict.items() if str(k) in ['8810','8811','8812','8813','8814','8815','8816','8821','8823','8826','8920']},
    {k: v for k, v in $params_dict.items() if str(k) not in ['8810','8811','8812','8813','8814','8815','8816','8821','8823','8826','8920']}
)
```

**Warning**: Do NOT use Evaluate with RF variable references in filter conditions — `k != $rf_variable` inside Evaluate causes `NameError: name 'RF_VAR_rf_variable' is not defined`. Use `Remove From Dictionary` keyword instead.

## Residue Detection After Edits

When modifying RF keywords, watch for leftover assignment lines like:
```robot
${fixpram}=    Set Variable    ${split}[0]
${unfixpram}=    Set Variable    ${split}[1]
```
These indicate incomplete refactoring — the FOR loop now populates the dicts but these lines reference a non-existent `${split}` variable.

Also watch for duplicate keyword definitions — if a replacement operation leaves partial content, RF will report "Keyword with same name defined multiple times."

## Unit Testing After Keyword Changes

Always run a single self-test after modifying RF keywords before running full test suites. Example:
```bash
robot --test "self-test" .
```
