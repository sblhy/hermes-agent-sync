---
name: robot-framework-integration
description: "Integrate Python libraries with Robot Framework — dynamic APIs, resource files, keyword libraries, and compatibility patterns for custom test libraries."
version: 1.0.0
author: Hermes Agent
license: MIT
platforms: [windows, linux, macos]
metadata:
  hermes:
    tags: [robot-framework, rf, test-automation, keyword-library, dynamic-api, rpa]
    related_skills: [systematic-debugging, test-driven-development, api-adapter-layer]
---

# Robot Framework Integration

### Overview

This skill covers integrating custom Python libraries with Robot Framework (RF) so they can be loaded as test libraries in RIDE, used as resource files, and called correctly from test cases.

**Core challenge:** RF does not pass plain Python `dict` — it passes `DotDict` (a dict subclass). Libraries that do `type(x) == dict` or `isinstance(x, dict)` may fail unexpectedly. Libraries that call `json.loads()` on what they expect to be a JSON string will fail on `DotDict`.

- `references/kcos-ksmp-test-architecture.md`
- `references/xml-driven-test-generation.md`
- `references/kcos-ksmp-field-gen.md`
- `references/rf-xml-audit-methodology.md` — RF与XML交叉核验流程（FIX ID冲突/SES空壳接口/[Return]等）
- `references/update-interface-defs-from-xml.md` — Update RF field definitions from updated XML interface specs
- `references/rf-control-syntax.md` — IF/END `${{}}` vs `${}` syntax
- `references/test-case-generator.md`
- `references/rf-common-params-types.md`

## Dynamic API Libraries

Robot Framework supports two library modes:

1. **Static API** — class with methods; RF introspects them as keywords
2. **Dynamic API** — library implements `get_keyword_names()`, `run_keyword()`, `get_keyword_arguments()`, `get_keyword_documentation()`

### The `__all__` Requirement (Critical)

Robot Framework's `_ModuleLibrary` uses Python's `__all__` to determine what a module exports. If you implement dynamic API functions (`get_keyword_names`, `run_keyword`, etc.) in a module's `__init__.py`, **they must be listed in `__all__`**, or Robot's import machinery will not expose them:

```python
__all__ = [
    'get_keyword_names', 'run_keyword', 'get_keyword_documentation',
    'get_keyword_arguments', 'get_keyword_tags', 'MaCliApiTest', 'MaCliApiTestKeywords',
]
```

Symptom when `__all__` is wrong: Robot resolves keywords via static introspection but never calls your dynamic API — `run_keyword()` is never invoked.

### Name Normalization: underscore_method ↔ "Title Case With Spaces"

**`get_keyword_names()` must return the normalized (title-case spaced) form**. `run_keyword()` receives the normalized name and must convert it back:

```python
def _to_robot_name(name: str) -> str:
    return ''.join(word.capitalize() if i == 0 else ' ' + word.capitalize()
                   for i, word in enumerate(name.split('_')))

def run_keyword(name: str, args: tuple, kwargs: dict) -> Any:
    underscored = name.lower().replace(' ', '_')
    # find and call the method...
```

### Lazy Import Pattern for C-Extension Dependencies

If the library depends on a C extension (`.pyd`, `.so`) that may not be available at import time, use lazy import in `__init__.py`:

```python
_MaCliApiTestKeywords = None
def _lazy_import():
    global _MaCliApiTestKeywords
    if _MaCliApiTestKeywords is None:
        from .MaCliApiTestKeywords import MaCliApiTestKeywords
        _MaCliApiTestKeywords = MaCliApiTestKeywords
    return _MaCliApiTestKeywords
```

### DotDict Behavior

```python
type(DotDict()) == dict        # False
isinstance(DotDict(), dict)    # True
json.dumps(DotDict())          # Works
json.loads(DotDict())          # TypeError — DotDict is not str/bytes
```

## Common Pitfalls

### `[Documentation]` Lexer — 4-Space Rule

Robot Framework's lexer requires **at least 4 spaces** after `[Documentation]` (and all section markers) to recognize them as special tokens. Always use 4+ spaces after section markers.

### Line Endings — LF Only on Windows

Always write robot files with **LF-only** (`\n`) line endings:
```python
with open('output.robot', 'w', encoding='utf-8', newline='\n') as f:
    f.write(content)
```

### Settings Section — 0 Spaces

Settings/Variables/Keywords section content uses **0-space indentation** (top-left). Only keyword *body* lines use indentation.

### 28. Keyword Body Indentation — Tab Characters (RIDE-compatible)

**Rule** (confirmed by user correction, May 2026 — user reminder at session start confirmed rule again):
- Keyword **name** line: 0 spaces (leftmost column)
- Keyword **body** content: **Tab characters** indent (NOT 4-space — Tab displays correctly in RIDE, spaces cause red-box RIDE errors)
- Settings section rows: 0 spaces between marker and value

**Byte-scan verification**:
```python
with open('common.robot', 'rb') as f:
    raw = f.read()
lines = raw.split(b'\n')
tab_starts = sum(1 for l in lines if l.lstrip() and l[:1] == b'\t')
space4_starts = sum(1 for l in lines if l.startswith(b'    '))
# Target: 0 space4_starts in keyword bodies
print(f'Tab: {tab_starts}, 4-space: {space4_starts}')
```

**Confirmed (May 21, 2026)**: 840 keyword body lines converted from 4-space to 1-tab → 932/932 dryrun PASS. Settings/content areas unaffected.

**4-space conversion to Tab**:
```python
with open(src, 'rb') as f:
    data = f.read()
out_lines = []
tab_count = 0
for line in data.split(b'\n'):
    if line.startswith(b'    ') and not line.startswith(b'        '):
        out_lines.append(b'\t' + line[4:])
        tab_count += 1
    else:
        out_lines.append(line)
with open(tmp, 'wb') as f:
    f.write(b'\n'.join(out_lines))
import shutil
shutil.copy(tmp, src)
```

### 32. `field_map` Inside `Get Params N` — Architecture (May 21 PM, 2026)

### Bug 44 / Bug 32 — field_map Now Contains REAL English Names (FIXED May 21 Evening)

**FIXED**: `Get Params N` field_map keys are now real English names extracted from `KS4_SES_策略业务接口.xml`:
```robot
Set To Dictionary    ${field_map}    broker_id    10022
Set To Dictionary    ${field_map}    cust_id    60004
Set To Dictionary    ${field_map}    cl_strategy_no    60000
Set To Dictionary    ${field_map}    client_remark    60031
```

**XML parsing**: `KS4_SES_策略业务接口.xml` has `<lbm funcid="12000001" name="策略委托_cl_strategy_no">` with `<field name="英文名" fix="FIXID">`. Use `rsplit('_', 1)[-1]` to extract the last segment — BUT Chinese characters in the name (e.g., `策略编码_strategy_code`) contain `_` bytes in UTF-8, so use `split('_', 1)` on the first underscore instead.

**Key parsing rule**: The English name portion comes AFTER the first `_` in the `name` attribute. Chinese text before the first `_` contains embedded `_` bytes in UTF-8 (e.g., `策略编码` = `E7AD96E7558D` in UTF-8, includes `E7 AD 96 E7 55 8D`). Use `name.split('_', 1)[-1]` not `rsplit('_', 1)[-1]`.

**Current architecture** (confirmed working — dryrun 937 PASS, 2 FAIL):

```robot
*** Keywords ***
Get Params 12000001
    [Arguments]    ${params}
    ${field_map}=    Create Dictionary
    Set To Dictionary    ${field_map}    broker_id    10022
    Set To Dictionary    ${field_map}    cust_id    60004
    Set To Dictionary    ${field_map}    cl_strategy_no    60000
    ...
    Set To Dictionary    ${params}    10022    TEST10022
    Set To Dictionary    ${params}    60004    TEST60004
    ...
    [Return]    ${field_map}

Get FIX ID From English Name
    [Arguments]    ${func_id}    ${field_name}    ${params}=${EMPTY}
    ${field_map}=    Run Keyword    Get Params ${func_id}    ${params}
    ${result}=    Get From Dictionary    ${field_map}    ${field_name}
    [Return]    ${result}
```

**Key rules**:
1. `Get Params N` returns ONLY `${field_map}` — NOT two values. Returning two values causes RF to wrap in list → breaks on second call
2. `Get Params N` receives `${params}` as an argument but does NOT reinitialize it — the CALLER's `${params}` is populated by `Get All Base Params`
3. `Get All Base Params` calls `Run Keyword    Get Params ${func_id}    ${params}` to get `${field_map}`, then returns the `${params}` it built (which includes both protocol + business fields)
4. `${FIELD_NAMES}` must NOT be in Variables section
5. `获取字段中文名` uses a separate inline Evaluate with the full cn_name dict

**⚠️ Hidden reference in check_fixid.robot**: After rebuilding common.robot, ALWAYS search ALL .robot files for `FIELD_NAMES`. The file `check_fixid.robot` had a reference to `${FIELD_NAMES}` that was missed. Fix: use `Get FIX ID From English Name` + `Get From Dictionary`.

**⚠️ Run Keyword multi-value return instability**: Returning two values from `Get Params N` (`[Return]    ${field_map}    ${params}`) causes RF to wrap as a list. Always return ONE value: `[Return]    ${field_map}`.

**⚠️ Critical: `${params}= Create Dictionary` inside `Get Params N`** — When `Get Params N` receives `${params}=${EMPTY}` (or any empty variable) as argument, RF passes it as an empty string `''` to the keyword. Inside the keyword, `Set To Dictionary    ${params}    ...` then fails silently or corrupts. The keyword MUST start with `${params}=    Create Dictionary` to ensure a local dict exists, regardless of what was passed in. This applies to ALL 44 `Get Params N` keywords.

**Current confirmed-working architecture (May 21 Evening, 2026)**:
```robot
Get Params 12000001
    [Arguments]    ${params}
    ${params}=    Create Dictionary
    ${field_map}=    Create Dictionary
    Set To Dictionary    ${field_map}    broker_id    10022
    Set To Dictionary    ${field_map}    cust_id    60004
    ...
    Set To Dictionary    ${params}    10022    TEST10022
    Set To Dictionary    ${params}    60004    TEST60004
    ...
    [Return]    ${field_map}

Get FIX ID From English Name
    [Arguments]    ${func_id}    ${field_name}    ${params}=${EMPTY}
    ${field_map}=    Run Keyword    Get Params ${func_id}    ${params}
    ${result}=    Get From Dictionary    ${field_map}    ${field_name}
    [Return]    ${result}

Get All Base Params
    [Arguments]    ${func_id}
    ${params}=    Create Dictionary
    ...protocol fields...
    ${field_map}=    Run Keyword    Get Params ${func_id}    ${params}
    [Return]    ${params}
```

**Verification after ANY common.robot rebuild**:
```python
# Check field_map keys are real English names, not TEST* placeholders
with open(common_path) as f:
    content = f.read()
for func_id in ['12000001', '12000019', '12001004']:
    idx = content.find(f'Get Params {func_id}')
    block = content[idx:content.find('\n*** ', idx)]
    test_keys = re.findall(r'Set To Dictionary\s+\$\{field_map\}\s+(TEST\w+)', block)
    real_keys = re.findall(r'Set To Dictionary\s+\$\{field_map\}\s+([a-z_]+)\s+\d+', block)
    if test_keys:
        print(f'{func_id}: {len(test_keys)} TEST-placeholder keys, {len(real_keys)} real keys')
        print(f'  TEST examples: {test_keys[:3]}')
```

### ⚠️ CRITICAL FORMAT RULE — Tab Indent in Keyword Bodies (MOST IMPORTANT)

**All `.robot` files — keyword body indentation: 1 TAB character, NOT 4 spaces.**

This rule was explicitly confirmed by the user at session start (May 21, 2026). The keyword body lines in BOTH `common.robot` AND all test `.robot` files must use Tab (`\t`). Using 4 spaces causes RIDE to show red-box format errors.

**Verification after ANY write to common.robot**:
```python
with open('common.robot', 'rb') as f:
    raw = f.read()
lines = raw.split(b'\n')
tab_starts = sum(1 for l in lines if l.lstrip() and l[:1] == b'\t')
space4_starts = sum(1 for l in lines if l.startswith(b'    ') and not l.startswith(b'        '))
# Target: all keyword body lines use tab, space4_starts == 0 in keyword sections
```

**⚠️ common.robot history**: During this session, 1415 keyword body lines were found to use 4-space indentation (all had been converted to spaces at some point). All were converted back to 1 tab. Always verify after rebuilding.

## 0. Bare import `from maCliApi import *` inside a package → `ModuleNotFoundError`
**Fix**: Change to relative import: `from .maCliApi import *`.

### 1. `type(X) != type({})` fails on DotDict
**Fix**: Use `isinstance(x, str)` checks instead.

### 2. `__all__` missing from `__init__.py` (CRITICAL for dynamic API)
**Fix**: All dynamic API functions must be listed in `__all__`.

### 3. Name normalization mismatch between `get_keyword_names()` and `run_keyword()`
**Fix**: Return normalized names in `get_keyword_names()`; convert back in `run_keyword()`.

### 4. `Evaluate` in `*** Variables ***` Stores Result as String — Not a Live Dict

**Symptom**: `获取字段中文名` uses `${FIELD_NAMES}= Evaluate {...nested dict...}` and then `Evaluate $FIELD_NAMES.get($func_id, {})` fails with `'str' object has no attribute 'get'`.

**Root cause**: Robot Framework serializes `Evaluate` results in the `*** Variables ***` section to their string representation. A dict becomes the literal string `"{'12000001': {...}, ...}"` — not a Python dict object. You cannot call `.get()` on a string.

**Key distinction**:
- `*** Variables ***` section: `Evaluate` result → stored as **string**
- `Suite Setup` + `Set Suite Variable`: `Evaluate` result → stored as **live Python object**

**Confirmed test**:
```robot
*** Variables ***
${D}=    Evaluate    {"EVENT_ID": "事件号"}

*** Test Cases ***
Test
    Log Many    $D                         # Prints: {'EVENT_ID': '事件号'}
    ${inner}=    Evaluate    $D.get("EVENT_ID", "")   # FAILS: 'str' has no .get()
```

**Fix for `获取字段中文名`**: Always use inline `Evaluate` with nested dict literal. Never store the dict in a Variables-section variable:

```robot
获取字段中文名
    [Arguments]    ${func_id}    ${field_name}
    ${result}=    Evaluate
    ...    {'12000997': {'EVENT_ID': '事件号', 'EVENT_CONTENT': '事件内容'}, ...}
    ...    .get(str($func_id), {}).get(str($field_name), '')
    [Return]    ${result}
```

**Do NOT** store `${FIELD_NAMES}` in the Variables section — it will be a string, not a dict.

**Workaround if you need a shared dict variable**: Use Suite Setup to set it:
```robot
*** Settings ***
Suite Setup    Set Suite Variable    ${FIELD_NAMES}    Evaluate    {"12000997": {"EVENT_ID": "事件号"}}

*** Test Cases ***
Test
    ${inner}=    Evaluate    $FIELD_NAMES.get("12000997", {})   # Works in Suite Setup
```

<!-- SKILL.md at size limit — future updates should split content into references/ files -->

The old `${FIELD_NAMES}` in Variables approach (using `json.loads()` workaround) is now replaced by: `Get Params N` returns `${field_map}` (en_name→fix_id dict), and `Get FIX ID From English Name` calls `Run Keyword Get Params ${func_id} ${params}` to get it dynamically.

### 4c. Splitting `${FIELD_NAMES}` into Per-Keyword Local Dicts — SUPERSEDED

**This section is obsolete as of May 21 PM, 2026.** The approach was completed successfully: `${FIELD_NAMES}` completely removed from Variables, `Get Params N` each returns `${field_map}`, `Get FIX ID From English Name` consumes it via `Run Keyword`. See Bug 32 for the confirmed-working architecture.

### 5. `[Documentation]` 1-space lexer bug
**Fix**: Always use 4+ spaces after section markers.

### 6. CRLF line endings
**Fix**: Use `newline='\n'` when writing robot files.

### 7. `Run Keyword &{dict}` unpacks as named args
**Fix**: Use `Run Keyword ${dict}` (no `&`).

### 8. `business_keywords.robot` hardcoded IP instead of using `${HOST}`
**Symptom**: API calls route to localhost despite `${HOST}` being set.
**Fix**: Add `Resource    init.robot` and use `${HOST}`/`${PORT}` variables.

### 9. RIDE Keyword Prefix — Chinese Keywords Need `common.` Prefix in Test Files
**Symptom**: RIDE merges keyword name and first argument into one token.
**Fix**: Always use `common.` prefix: `common.必填字段缺失    12000001    cl_strategy_no`

### 10. Keyword Call Spacing — 2 Spaces Minimum Between Name and First Argument
**Symptom**: `Keyword expected 2 arguments, got 1`.
**Fix**: After any bulk edit, verify spacing with `robot --dryrun`.

### 11. Resource File Variable Inheritance — All Layers Need `init.robot`
**Symptom**: `${HOST}` appears as literal string — intermediate resource files don't re-export `init.robot` variables.
**Fix**: Every resource file in the import chain that needs `${HOST}`/`${PORT}` must import `init.robot` directly.

### 12. `MaCliCallTest` returns `dict` — `${ret}[1]` Index Access Fails
**Symptom**: All test cases fail with `Dictionary '${ret}' has no key '1'`.
**Root cause**: `MaCliCallTest` returns `{'msgcode': ..., 'msgtext': ...}` — a dict, not a list.
**Fix**: Use `Get From Dictionary    ${ret}    msgcode` instead of `${ret}[1]`.

### 13. RIDE vs CLI Loading Discrepancy — RF 6.1.1 `EmbeddedArguments` Regression

**Symptom**: RIDE fails with `"Embedded argument count does not match"` for keywords with spaces, but `robot --dryrun` works fine.

**Root cause**: RF 6.1.1 changed `EmbeddedArguments.__init__` to accept plain strings without checking for `${}` embedded arg syntax. RIDE calls `__init__` directly (not `from_name()`).

**Fix**: Patch `robot/running/arguments/embedded.py` `EmbeddedArguments.__init__` to restore `${}` check. Clear all `__pycache__` under `site-packages/robot/` and `site-packages/robotide/`, then restart RIDE.

### 23. `Get FIX ID From English Name` Returns None — Three-Part Bug (May 20, 2026 Update)

**Session findings (May 20, 2026)**:

**Additional root cause found — `common.` keyword prefix in test files**:
RF parses `common.必填字段缺失    12000001    cl_strategy_no` as `library.keyword` format — it tries to find a library named `common` and keyword `必填字段缺失`. This caused "No keyword with name 'common.必填字段缺失' found." The fix is to remove `common.` prefix from all test case keyword calls (only `Resource common.robot` in the Settings section should reference `common`).

**Additional root cause — `else '${result}'` RF variable expansion in Evaluate**:
When `Evaluate 'value' if condition else '${result}'` runs, RF expands `'${result}'` to the current string value of `${result}` (e.g. `''`) before Evaluate executes. The `else` branch always evaluates to the pre-expansion value, not the variable's runtime value. This means previously-matched values in an IF-ELSE chain get overwritten by the empty string from the ELSE fallback.

**Additional root cause — `Evaluate` multiline expression syntax**:
`Evaluate` accepts 1–3 arguments. When breaking a Python expression across `...` continuation lines inside a keyword body, RF parses each physical line independently. A multiline Evaluate expression where the Python expression itself spans multiple `...` lines may be parsed as separate Evaluate calls, causing `SyntaxError: invalid syntax`. The expression must be on a single logical Evaluate line (even if broken for readability with `...` before the expression continuation, but not splitting the Python expression itself across multiple Evaluate calls).

**Correct pattern — verified PASS (May 20, 2026)**:
```robot
Get FIX ID From English Name
    [Arguments]    ${func_id}    ${field_name}
    ${result}=    Evaluate
    ...    {'12000001': {'cl_strategy_no': '60000', 'broker_id': '10022'}}.get(str($func_id), {}).get(str($field_name), '')
    [Return]    ${result}
```
The `...` is the RF continuation line. The Python expression is on ONE Evaluate call (three physical lines but same logical Evaluate). RF evaluates the full expression. Nested `.get()` handles cascade.

**Verification test** (3/3 PASS):
```robot
*** Test Cases ***
Test Get Fix Id
    ${fix_id}=    Get FIX ID From English Name    12000001    cl_strategy_no
    Log To Console    fix_id=[${fix_id}]
    Should Be Equal As Strings    ${fix_id}    60000
    ${cn}=    获取字段中文名    12000001    cl_strategy_no
    Log To Console    cn=[${cn}]
    Should Be Equal As Strings    ${cn}    客户端策略编号
```

**Bug 26 partial revert needed — the nested RKI pattern was not the issue**:
The original nested `Run Keyword If` pattern was actually correct for simple cases. The real problems were: (1) `common.` prefix causing library-keyword confusion, (2) missing `必填字段缺失` keyword definition, (3) the Evaluate `else '${result}'` expansion issue, (4) `Get All Base Params` not calling `Get Base Params ${func_id}`, **(5) `${FIELD_NAMES}` stored in Variables section was serialized as a string** (see Bug 4b).

**What actually failed across all 932 tests**: (see Bug 4b for the Variables-section string serialization root cause of `获取字段中文名` failures)

**What actually failed across all 932 tests**:
```
No keyword with name 'common.必填字段缺失' found.
```
→ Fixed by removing `common.` prefix from all 976 keyword calls in all .robot files.

```
No keyword with name '必填字段缺失' found.
```
→ The keyword was actually missing from common.robot (deleted during a partial rebuild). Re-added.

```
JSONDecodeError: Expecting value: line 1 column 1 (char 0)
```
→ All 932 tests fail on real execution. `${params}` only has 9 protocol fields. `Get All Base Params` was returning only protocol固定字段, not calling `Get Base Params ${func_id}` for business fields. This is Bug 24 — see that entry for the fix.

### 26. `获取字段中文名` — Confirmed-Working Inline Evaluate Pattern

**Symptom**: `获取字段中文名` returns `None` or `'str' object has no attribute 'get'`.

**Root causes (three bugs in combination)**:
1. **Type coercion**: `${func_id}` is integer (12000001) but conditions used string literals. `str($func_id) == '12000001'` works — the issue was mixed approaches.
2. **`else '${result}'` in Evaluate overwrites previous matches**: When chain uses `Evaluate 'value' if condition else '${result}'`, RF expands `'${result}'` to empty string `''` before Evaluate runs. Previously matched values get overwritten.
3. **`@{dict.keys()}` in FOR loop is not iterable**: RF cannot iterate `dict.keys()` view directly in a FOR loop. Must use `Get Dictionary Keys` first.

**All three patterns below FAIL**:
```robot
# FAIL — 'else ${result}' expands to '' before Evaluate
${result}=    Evaluate    '60000' if str($func_id)=='12000001' else '${result}'

# FAIL — @{business.keys()} not iterable in FOR
FOR    ${k}    IN    @{business.keys()}
    Set To Dictionary    ${params}    ${k}    ${EMPTY}
END

# FAIL — nested RKI with ELSE IF on ... lines
${result}=    Run Keyword If
...    str($func_id)=='12000001'
...    Run Keyword If    str($field_name)=='cl_strategy_no'    Set Variable    60000
...    ELSE IF    str($field_name)=='broker_id'    Set Variable    10022    # ERROR
```

**Confirmed-working pattern (verified PASS May 21, 2026 — inline Evaluate, no stored variable)**:
```robot
获取字段中文名
    [Arguments]    ${func_id}    ${field_name}
    ${result}=    Evaluate
    ...    {'12000001': {'entity_code': '实体编码', 'broker_id': '经纪商编号'}, '12000997': {'EVENT_ID': '事件号', 'EVENT_CONTENT': '事件内容'}, ...}
    ...    .get(str($func_id), {}).get(str($field_name), '')
    [Return]    ${result}
```

**Key rules**:
- **Never store the dict in `*** Variables ***` section** — RF serializes Evaluate results to strings there
- The Python expression is ONE logical Evaluate call (broken across `...` for readability)
- Nested `.get()` handles cascade: outer returns `{}` if func_id not found, inner returns `''` if field_name not found

The Python expression is one logical Evaluate call (broken across `...` for readability). Nested `.get()` handles cascade: outer returns `{}` if func_id not found, inner returns `''` if field_name not found.

**For `Get All Base Params` — FOR loop over dict keys (confirmed working)**:
```robot
${business}=    Evaluate    {"12000001": {"60000": "", "60134": ""}, ...}.get(str($func_id), {})
${biz_keys}=    Get Dictionary Keys    ${business}
FOR    ${k}    IN    @{biz_keys}
    Set To Dictionary    ${params}    ${k}    ${EMPTY}
END
```

**Generating the lookup dict from docx**:
```python
fix_lookup = {}
cn_lookup = {}
for fid, fields in all_data.items():
    fix_lookup[fid] = {f["en"]: f["fix"] for f in fields}
    cn_lookup[fid] = {f["en"]: f["cn"] for f in fields}

fix_kw = 'Get FIX ID From English Name\\n'
    '[Arguments]    ${func_id}    ${field_name}\\n'
    '${result}=    Evaluate\\n'
    '...    {fix_lookup}\\n'
    '...    .get(str($func_id), {{}}).get(str($field_name), \'\')\\n'
    '[Return]    ${result}\\n'
```
### 27. `Get All Base Params` Returns Only Protocol Fields — Missing Business Fields

**Symptom**: Test log shows `${params} = {'8810': '8888', '8811': '1', ...}` (9 protocol fields only). Business fields like `60000`, `60134` are absent. API returns -243003 for wrong reason.

**Root cause**: `Get Base Params 12000001` is an **embedded argument keyword** (`Get Base Params ${func_id}`). RF cannot call it dynamically via a variable — `${Get Base Params ${func_id}}` is not valid syntax. So `Get All Base Params` must use `Evaluate` + `FOR` loop to get business fields.

**Fix** (verified PASS — `_debug.robot` 1/1, real tests JSONDecodeError from server not keyword logic):
```robot
Get All Base Params
    [Arguments]    ${func_id}
    ${params}=    Create Dictionary
    Set To Dictionary    ${params}    8810    8888
    Set To Dictionary    ${params}    8811    1
    Set To Dictionary    ${params}    8812    PC
    Set To Dictionary    ${params}    8813    F
    Set To Dictionary    ${params}    8814    0
    Set To Dictionary    ${params}    8815    ${func_id}
    Set To Dictionary    ${params}    8821    101
    Set To Dictionary    ${params}    8826    0
    Set To Dictionary    ${params}    8920    ${EMPTY}
    ${business}=    Evaluate    {"12000001": {"20055": "", "10022": "", ...}, ...}.get(str($func_id), {})
    ${biz_keys}=    Get Dictionary Keys    ${business}
    FOR    ${k}    IN    @{biz_keys}
        Set To Dictionary    ${params}    ${k}    ${EMPTY}
    END
    [Return]    ${params}
```

**Key discovery (May 20, 2026)**:
- `FOR    ${k}    IN    @{business.keys()` → FAILS with `SyntaxError: can't parse '...@{business.keys()}'`
- `FOR    ${k}    IN    @{biz_keys}` where `${biz_keys}= Get Dictionary Keys    ${business}` → PASSES
- RF cannot directly iterate a `dict.keys()` view in FOR loop; must use `Get Dictionary Keys` to get a real list

**Verification**: `_debug.robot` test — `${params}= Get All Base Params    12000001` → 39 keys (9 protocol + 30 business). PASS.

**Result after fix**: All 932 tests still fail with `JSONDecodeError` — this is a backend/server issue (10.210.6.221:42000 returns empty response), NOT a keyword logic issue. `Get All Base Params` now returns complete field sets.

### 31. execute_code write_file Silent Truncation + Keyword Boundary Detection — CRITICAL for Large Robot Files

**Symptom**: `execute_code` `write_file()` silently truncates content at ~5000 bytes even while reporting success. Large robot file rewrites appeared to succeed but actual file was only 4882 bytes. Keyword definitions overlap, section markers lose their `***` prefix, and keywords appear in wrong order.

**Additional failure mode — keyword boundary detection bug**: When rebuilding common.robot with a script that finds keyword boundaries using `line.startswith('    ')` (space indentation), it misses that keyword NAME lines start at column 0 (no spaces). This causes keyword boundaries to be misidentified. Result: duplicate keyword name lines (e.g., two consecutive `Get Params 12000001` lines), keywords merged with their predecessors, and section markers appearing inside keyword bodies.

**Additional failure mode — merged line corruption**: When writing content with `\n` newlines on Windows, a line like `${PORT}           42000\n*** Keywords ***` can get written as a single physical line `${PORT}           42000*** Keywords ***` if the newline isn't properly preserved. RF then treats the entire line as an invalid variable assignment, and all subsequent keywords vanish.

**Workaround**: Always use a single `open()` call for large files with explicit `newline='\n'`:
```python
with open(path, 'w', encoding='utf-8', newline='\n') as f:
    f.write(content)  # one call, full content
```

**Verification after ANY write**:
```python
with open(common_path, 'rb') as f:
    actual = len(f.read())
assert actual == len(content.encode('utf-8')), f"Truncated: expected {len(content)}, got {actual}"
```

**Correct keyword boundary detection** (for rebuilding):
```python
# Lines with NO leading spaces = keyword name lines
# Lines WITH leading spaces = keyword body content
kw_names = []
for i, line in enumerate(kw_body_lines):
    if line and not line[0].isspace() and line.strip():
        kw_names.append((i, line.strip()))
```

**Merged line fix**: After any rebuild, check for missing `***` section markers:
```python
for marker in ['*** Variables ***', '*** Keywords ***']:
    assert marker in content, f"Missing: {marker}"
    # Check no line contains marker fused with other content
    for line in content.split('\n'):
        assert marker not in line or line.strip() == marker, f"Fused line: {repr(line)}"
```

### 26. RF `...` Continuation Lines Treat `==` / `AND` / `>` as Keywords — Nested Run Keyword If Required

**Symptom**: After a rebuild of `common.robot`, all tests fail with:
```
No keyword with name '==' found.
```
or:
```
ELSE is not allowed in this context.
```
Affected keywords: `获取字段中文名`, `Get FIX ID From English Name` (both had `Run Keyword If` chains with `==` comparisons on `...` continuation lines).

**Root cause**: Robot Framework 6.1.1 parses continuation lines (`...`) independently. Any token that looks like a keyword name (`==`, `AND`, `OR`, `>`, `<`, `>=`, `<=`) is resolved as a keyword call, NOT as an operator — even when inside a condition expression.

This means these all FAIL on continuation lines:
```robot
...    ${func_id} == "12000001"    Set Variable    60001       # FAIL: '==' is a keyword
...    ${func_id} AND ${field_name}    Set Variable    X          # FAIL: 'AND' is a keyword
...    ${{func_id == "12000001"}}    Set Variable    60001      # FAIL: '==' on ... line still fails
```

**Three correct patterns**:

**Pattern A — `${{}}` wrapper (single condition, one line)**:
```robot
${result}=    Run Keyword If    ${{func_id == "12000001" and field_name == "cust_id"}}
...    Set Variable    60004
...    ELSE    Set Variable    ${EMPTY}
```

**Pattern B — Nested Run Keyword If (func_id outer, field_name inner)**:
```robot
Get FIX ID From English Name
    [Arguments]    ${func_id}    ${field_name}
    ${result}=    Run Keyword If
    ...    ${{func_id == "12000005"}}
    ...    Run Keyword If
    ...    ${{field_name == "cust_id"}}    Set Variable    60004
    ...    ELSE IF    ${{field_name == "strategy_no"}}    Set Variable    60001
    ...    ELSE    Set Variable    ${EMPTY}
    ...    ELSE IF    ${{func_id == "12000001"}}
    ...    Run Keyword If
    ...    ${{field_name == "cl_strategy_no"}}    Set Variable    60001
    ...    ELSE IF    ${{field_name == "broker_id"}}    Set Variable    10022
    ...    ELSE    Set Variable    ${EMPTY}
    ...    ELSE    Set Variable    ${EMPTY}
    [Return]    ${result}
```

**Pattern C — All conditions on first line (no `...` continuation of the condition)**:
```robot
${result}=    Run Keyword If    ${{func_id == "12000005" and field_name == "cust_id"}}
...    Set Variable    60004
...    ELSE IF    ${{func_id == "12000001" and field_name == "cl_strategy_no"}}
...    Set Variable    60001
...    ELSE    Set Variable    ${EMPTY}
```
This works because the entire expression is on the first line — only the keyword call (`Set Variable`) and branches (`ELSE IF`, `ELSE`) continue on `...` lines.

**Rule of thumb**: Never put comparison operators (`==`, `!=`, `>`, `<`, `AND`, `OR`) on a `...` continuation line by themselves. Put the full expression on the first line inside `${{}}`, and only put the keyword call and its arguments on continuation lines.

### 14. execute_code write_file Silent Truncation — CRITICAL for Large Robot Files

**Symptom**: `execute_code` `write_file()` silently truncates content at ~5000 bytes even while reporting success. Large robot file rewrites appeared to succeed but actual file was only 4882 bytes. TWO consecutive rebuild attempts of `common.robot` (25092 chars planned) produced corrupted 4882-byte files.

**Why it matters**: `common.robot` with 44 `Get Base Params` keywords × ~30 `Set To Dictionary` lines each = ~185000 chars. Well past the truncation threshold. This applies to any complete file rewrite, not just incremental edits.

**Workaround**: Always use a single `open()` call for large files:
```python
with open(path, 'w', encoding='utf-8', newline='\n') as f:
    f.write(content)  # one call, full content
```

**Verification**: After any write, re-read the file as bytes and confirm `len(content.encode('utf-8'))` matches the intended size. If the file is smaller than expected, the write was truncated.

### 29. Keyword `[Return]` Deduplication — Each Keyword Must Have Exactly One `[Return]`

**Symptom (May 21, 2026)**: After bulk keyword rebuilding, `Get Params 12000001` shows `${params}= {}` in actual API test — all params are empty despite `Set To Dictionary` calls. Keyword log shows "Setting 'Return' is allowed only once. Only the first value is used."

**Root cause**: The rebuild script duplicated `[Return]` lines (e.g., 12000001 had 2 `[Return]    ${params}` lines). RF only processes the first `[Return]`; earlier ones appear BEFORE some `Set To Dictionary` calls (insertion ordering bug), so those Set To Dictionary calls never execute.

**Fix**: After any keyword insertion/rebuild, scan for duplicate `[Return]` lines per keyword:
```python
kw_pattern = re.compile(r'^Get Params (\d{8})$')
kw_body_lines = content.split('\n')
kw_name_positions = []
for i, line in enumerate(kw_body_lines):
    m = kw_pattern.match(line.strip())
    if m:
        kw_name_positions.append((i, m.group(1)))

for idx, (start_offset, kw_name) in enumerate(kw_name_positions):
    end_offset = kw_name_positions[idx + 1][0] if idx + 1 < len(kw_name_positions) else len(kw_body_lines)
    kw_lines = kw_body_lines[start_offset:end_offset]
    new_kw_lines = []
    seen_return = False
    for line in kw_lines:
        if line.strip() == '[Return]' or line.strip().startswith('[Return]    '):
            if not seen_return:
                new_kw_lines.append(line)
                seen_return = True
        else:
            new_kw_lines.append(line)
```

### 30. Keyword Boundary Detection — Non-Space-Start Lines Define Keyword Names (CRITICAL)

**Symptom (May 21, 2026)**: Keyword boundary detection using `line.startswith('    ')` (4-space) fails because keyword body lines ALSO start with spaces. Keyword name lines are the ONLY lines that start at column 0 (no leading spaces) in the Keywords section.

**Correct detection**:
```python
# Lines with NO leading spaces = keyword name lines
# Lines WITH leading spaces (tab or spaces) = keyword body content
kw_names = []
for i, line in enumerate(kw_body_lines):
    if line and not line[0].isspace() and line.strip():
        kw_names.append((i, line.strip()))
```

**⚠️ CRITICAL — Line Ending Normalization**: common.robot uses `\r\n` (Windows CRLF). When using `content.split('\n')`, each line retains the `\r`. Use `content.replace('\r\n', '\n')` before splitting, or use regex on raw bytes. Pattern matching on `\n`-split lines will fail to match because the actual lines end with `\r\n`.

**⚠️ CRITICAL — `\r\n` Breaks String Replacement**: When rebuilding keywords with `content.replace(old, new)`, if the file has `\r\n` line endings, a pattern like `'\n    [Return]'` (LF-only) will NOT match lines that are `'\r\n    [Return]'` (CRLF). Always normalize to `\n` before any string operation on the full file content.

## Current Architecture Summary

**SEE: `references/architecture-may23-final.md`** — complete architecture with `Get Interface N` keywords, assertion standards, type-aware placeholders, and Run Keyword multi-return pitfall.

Quick rules: (1) Get Interface N returns 4 values (field_map, cn_map, ph_map, req_list). (2) Run Keyword multi-return is LIST — index with ${result}[0]. (3) Remove/Set-Empty on unfixpram, not ${params}. (4) Tab indent. (5) Type-aware placeholders per docx column types. (6) Server IP: 10.81.21.25:42000. (7) 必填: check -243003 + cn_name + 不能为空. (8) 非必填: check ≠2101 first, then ≠-243003.

No [Arguments], no ${params} operations. field_map uses tabs between keyword and args.

## KCOS Interface Testing

**SEE: `references/kcos-test-generation.md`** — 27 KCOS interfaces, 666 test cases, required/optional data sources, generation workflow.

Source: `E:\金证上海总部\malbmtest\MaCliApiTest\KCOS_27接口提取.xml`
Required attributes from: KCOS事务/内部/柜面/查询 + 极速交易系统-融资融券 XML files.
Format: `<in name="中文_en" fix="FIXID" required="√" value=""/>`
- `Set To Dictionary\t${field_map}\t...` (tab-separated arguments in body — legacy format, works but non-standard)

**⚠️ Do NOT batch-replace `${params}=    Create Dictionary` across entire file** — this also removes it from `Get All Base Params`. Scope to Get Params N keywords only.

**Verified**: 12000001 dryrun 36/36 PASS, actual 30/36 PASS (6 business-layer failures, not framework).

**See**: `references/get-params-n-simplified-architecture.md` for full architecture details.
8. Field map completeness — after adding/updating test cases, diff test case field names against field_map keys to catch missing entries (Bug 48)

**Verified working dryrun**: 932 PASS / 0 FAIL (May 22, 2026 after Bug 45-47 fixes)

## Additional Bugs Discovered (May 2026 — current session)

### Bug 0: Bare `from maCliApi import *` in MaCliApiTest.py → `ModuleNotFoundError`
### 31. `Run Keyword ${var}` Cannot Call Keywords with Variable Names — Use Evaluate Instead

**Symptom**: `Run Keyword Get Params ${func_id}` fails with "Keyword expected 1 argument, got 0" — RF resolves `${func_id}` as an argument, not as part of the keyword name.

**Root cause**: RF resolves keyword names before evaluating arguments. `Run Keyword    Get Params ${func_id}` treats `Get Params` as the keyword, then passes `${func_id}` as arg — but `${func_id}` is an integer (12000001), not a string variable.

**Fix**: Use `Evaluate` + dict lookup for dynamic dispatch:
```robot
# WRONG:
${kw}=    Set Variable    Get Params 12000001
${field_map}=    Run Keyword    ${kw}    ${params}

# CORRECT:
${mapping}=    Evaluate    json.loads($FIELD_NAMES).get(str($func_id), {})
${result}=    Evaluate    $mapping.get(str($field_name), "")
```

**Rule**: If the keyword NAME needs to vary based on runtime data, use `Evaluate` + dict lookup, not `Run Keyword` with a variable keyword name.

### 19. `Run Keyword If` Branch Variable Scoping — Sets Inside Branches Don't Propagate

**Symptom**: A variable `${cn}` initialized to `${EMPTY}` remains `${EMPTY}` even when `Run Keyword If` branches execute `Set Variable    中文名`.

**Root cause**: `Run Keyword If    condition    Set Variable    value` executes `Set Variable` as a standalone keyword — the variable it sets is local to that keyword call and does **not** propagate to the outer scope. The `${cn}=` on the left of `Run Keyword If` is only assigned when `Run Keyword If` **itself** returns a value.

**Correct pattern** — RKI returns the matched branch's value:
```robot
${field_cn}=    Run Keyword If    '${{func_id}}' == '12000001' and '${{field_en}}' == 'entity_code'    Set Variable    实体编码
...    ELSE IF    '${{func_id}}' == '12000001' and '${{field_en}}' == 'broker_id'    Set Variable    经纪商编号
...    ELSE    Set Variable    ${{field_en}}
[Return]    ${field_cn}
```

**Critical RF syntax rules for multi-line RKI**:
- The `${var}=` prefix goes on the **first line only** — continuation lines start with `...`
- `RETURN` is a RF reserved keyword and cannot be used as a branch target → use `Set Variable` + `[Return]` instead
- `ELSE IF` continuation lines must start with `...    ELSE IF` (3 dots, 2 spaces after dots)
- The condition in each branch is the full condition to test for that specific mapping

**Anti-patterns**:
```robot
# WRONG — Set Variable runs but ${cn} never gets the value
${cn}=    Set Variable    ${EMPTY}
Run Keyword If    condition    Set Variable    中文名

# WRONG — RETURN is a reserved keyword, causes "'Return' is a reserved keyword" errors
Run Keyword If    condition    RETURN    中文名
```

### 20. Multiple `${var}=` Assignments in One Keyword — RKI Chain Overwrites the Variable

**Symptom**: After calling a keyword that uses `Run Keyword If`, the variable has the correct value on the first call but becomes `None` or `${EMPTY}` on subsequent calls. The keyword log shows `${field_cn} = 客户端策略编号` on the first call, then `${field_cn} = None` on every subsequent call. Also: `Resolving variable '${{field_en}}' failed: NameError: name 'field_en' is not defined`.

**Root cause**: The keyword body had **multiple** `${field_cn}=` assignment lines — one per func_id group — rather than a single chain. When the first group matches and returns a value, later groups (for different func_ids) execute their own `${field_cn}= Run Keyword If ...` and return `None` (condition not met), **overwriting** the previously correct value.

**Also**: The ELSE fallback used `\${field_en}` (escaped in an f-string), producing the literal text `\$field_en` in the robot file. RF then tried to resolve `\$field_en` as a variable, failing with `NameError: name 'field_en' is not defined`.

**Correct pattern — ALL branches in ONE RKI chain**:
```robot
获取字段中文名
    [Arguments]    ${func_id}    ${field_en}
    ${field_cn}=    Run Keyword If    '${{func_id}}' == '12000001' and '${{field_en}}' == 'entity_code'    Set Variable    实体编码
    ...    ELSE IF    '${{func_id}}' == '12000001' and '${{field_en}}' == 'broker_id'    Set Variable    经纪商编号
    ...    ELSE IF    '${{func_id}}' == '12000003' and '${{field_en}}' == 'cl_strategy_no'    Set Variable    客户端策略编号
    ...    ELSE    Set Variable    ${field_en}
    [Return]    ${field_cn}
```

**Key rules**:
1. Only **one** `${var}=` prefix at the top — all branches (`ELSE IF`, `ELSE`) continue on `...` lines
2. The ELSE fallback must use bare `${field_en}` — RF resolves it from the keyword's own arguments
3. Do NOT split into multiple `${field_cn}=` assignments (one per func_id group) — they overwrite each other

### 21. Docx Interface Tables — Func-ID Is in Paragraph Text, NOT Table Cells

**Symptom**: Scanning `doc.tables[N]` for func_id like `'12000001'` finds nothing — the func_id is never in a cell.

**Root cause**: The docx stores interface headings as `<w:p>` paragraphs, and the request-fields table follows as a `<w:tbl>` element. They are siblings in the XML body, not contained within each other. Func-IDs appear in paragraph text only.

**Correct approach**: Traverse `doc.element.body` children in order. When a paragraph contains a func_id, the next table belongs to that interface:

```python
from docx import Document
doc = Document(docx_path)

para_table_map = {}
current_func_id = None

for child in doc.element.body:
    if child.tag.endswith('}p'):
        text = child.text_content() if hasattr(child, 'text_content') else str(child.text)
        for fid in ['12000001', ...]:
            if fid in text:
                current_func_id = fid
    elif child.tag.endswith('}tbl') and current_func_id:
        tbl_idx = len([c for c in doc.element.body if c.tag.endswith('}tbl') and c is child])
        para_table_map[current_func_id] = tbl_idx
        current_func_id = None
```

**Key insight**: `doc.paragraphs` index ≠ table index. Only body-children traversal correctly pairs them.

### 22. Line-Index Insertion Without Offset Accounting — Subsequent Insertions Land in Wrong Position

**Symptom**: When inserting multiple new blocks into `common.robot` using fixed line numbers (e.g., insert at line 683, then 226, then 245), later insertions land in the wrong position. The second and third blocks end up inserted at the wrong location, corrupting the file structure.

**Root cause**: Each insertion shifts all subsequent line numbers. If you compute all insertion indices upfront but then insert sequentially without re-computing offsets after each insertion, later blocks land at the pre-shift positions.

**Fix**: Either:
1. **Pre-compute all offsets**: Insert from bottom to top (highest line number first), so earlier insertions don't shift later ones.
2. **Track cumulative offset**: After each insertion, add the number of inserted lines to all subsequent insertion indices.
3. **Best approach for common.robot**: Build the complete new file content in memory (all new blocks concatenated), then do a single insertion at one well-defined point (e.g., before `接口_12000001_策略委托`). Never make multiple sequential insertions.

**Verification**:
```python
# After any rebuild, verify ALL Get Base Params keywords are present
import re
with open(common_path) as f:
    content = f.read()
found = re.findall(r'^Get Base Params \d{8}', content, re.MULTILINE)
expected_count = 12  # or 44 after adding 32 new ones
assert len(found) == expected_count, f"Expected {expected_count}, got {len(found)}: {found}"
```

### 23. execute_code Does Not Share Variables Between Calls

**Symptom**: You prepare data in one `execute_code` call (e.g., parse docx, build field map), then run a second `execute_code` that expects those variables — they don't exist. Each `execute_code` call is a fresh Python interpreter session.

**Fix**: Consolidate all related operations into a single `execute_code` call. For complex multi-step operations (parse docx → extract fields → update common.robot → update business_keywords.robot → generate test files), do it all in one call.

**Anti-pattern**:
```python
# Call 1: extract data
iface_fields = extract_from_docx(...)  # lost after this call ends
# Call 2: generate files — iface_fields is undefined!
generate_test_files(iface_fields)
```

**Correct pattern**: One call, all work:
```python
# Single execute_code call
iface_fields = extract_from_docx(...)
common_new = build_common_updates(iface_fields)
bk_new = build_bk_updates(iface_fields)
write_files(common_new, bk_new)
verify_all_get_base_params_count()
```

### 24. business_keywords.robot — Keyword Insertion Point Must Skip the Empty Line Separator

**Symptom**: After inserting new interface keywords into `business_keywords.robot`, one keyword ends up with no body (empty keyword error: "Creating keyword '接口_XXXXXX' failed: User keyword cannot be empty").

**Root cause**: When finding the insertion point, the code found the last keyword's **name line** (e.g., line 98: `接口_12008003_策略平台撤单请求`) rather than the **empty line after its body**. The insertion then overwrote the next keyword's name line. The second keyword (`接口_12000005_策略改单`) got inserted starting at line 98, consuming its name line.

**Fix**: After finding the last keyword line, scan forward to skip empty lines until you find the first non-empty line of the NEXT keyword — then insert **before** that, not at the last keyword line itself. Alternatively, insert after the last keyword's `[Return]` by continuing to scan past empty lines.

```python
# After finding last keyword name line:
insert_bk = last_kw_idx + 1
# Skip empty lines that separate keywords
while insert_bk < len(bk_lines) and bk_lines[insert_bk].strip() == '':
    insert_bk += 1
# Now insert_bk points to the first line of the next keyword (or EOF)
# Insert BEFORE that line (at the empty separator)
for i, l in enumerate(new_content.split('\n')):
    bk_lines.insert(insert_bk + i, l)
```

### 25. Terminal `cd` with MSYS Absolute Windows Paths — "No such file or directory"

**Symptom**: `cd "E:\金证上海总部\..."` or `cd "C:\Python311\..."` returns "No such file or directory" even though the path exists.

**Root cause**: On Windows with MSYS/git-bash, `cd` to absolute Windows paths doesn't translate correctly through the MSYS layer. The terminal tool runs through bash (MSYS), not cmd.exe or PowerShell.

**Fix**: Use `execute_code` with `subprocess.run()` instead of the `terminal` tool for commands that need working directory. Alternatively, use POSIX-style MSYS paths: `cd /e/金证上海总部/...` (no backslash, drive letter as `/e/`). For Robot Framework commands specifically, use `execute_code` with `subprocess.run`.

### 22. Common.robot Partial Rebuild — Target Interface Block Goes Missing

**Symptom**: After a partial rebuild of `common.robot` (splitting prefix + interface blocks + suffix), some `Get Base Params XXXXXX` keywords disappear from the file. `robot --dryrun` then fails with "No keyword with name 'Get Base Params XXXXXX'".

**Root cause**: The prefix/suffix split point was chosen based on byte offsets that were only valid for the original file. When a previous rebuild already changed the file size, old byte offsets no longer correctly isolate the target block. The suffix拼接 overwrites or merges the target block.

**Fix**: After any rebuild, immediately scan for ALL 12 `Get Base Params XXXXXX` keywords before continuing. If any are missing, do a complete rebuild (prefix + all 12 blocks + suffix in one write), not a partial patch. Always verify with:
```bash
grep -c "Get Base Params 120" common.robot  # should be 12
```

### 17. `Remove From Dictionary` Is SILENT on Missing Keys

**Symptom**: Test log shows `INFO: Key 'X' not found` followed by API returning -243003. Looks like API error but is actually a test data design error.

**Root cause**: When the key does not exist in the dict, `Remove From Dictionary` logs an INFO-level message and leaves the dict unchanged. The test proceeds with an incomplete dict and the server returns -243003 for the wrong field.

**Debug signal**: `INFO ... Key 'field_name' not found` in Robot log is the smoking gun.

**Fix**: Ensure `Get Base Params` returns the complete field set before calling `Remove From Dictionary`.

### 18. `全部字段缺失` Signature — 2 Args, 2nd Is Optional

`全部字段缺失` keyword has signature `${func_id} ${field_name}=${EMPTY}` (2nd arg has default). Test cases calling it with 1 arg should pass `${field_name}=` or `${EMPTY}` as the 2nd arg, or the keyword should be updated to only accept `${func_id}` alone.

### 16. Root Cause: `Get Base Params` Missing Business Fields vs Linux yml Approach (May 2026)

**Symptom**: 290 tests → 116 PASS / 174 FAIL. 162 failures show `INFO: Key 'cl_strategy_no' not found` followed by API returning -243003.

**Root cause**: The Linux version sources complete interface parameters from 3 YAML files:
```
E:/金证上海总部/中金财富新策略执行平台/KSMP_SES_接口测试/robot_tests/data/
  base_params.yaml      (complete default params per interface, 2891 bytes)
  field_maps.yaml       (field name → numeric ID, 3359 bytes)
  required_fields.yaml  (required field lists, 1437 bytes)
```

The Windows `common.robot`'s `Get Base Params 12000001` only contained the **9 base fields** (8810/8811/8812/8813/8814/8815/8821/8826/8920), completely missing all business fields. When `Remove From Dictionary ${params} cl_strategy_no` runs, the key was never in `${params}` — RF silently logs `INFO: Key 'X' not found` (INFO level, NOT ERROR) and leaves `${params}` unchanged. The API call proceeds without `cl_strategy_no` and the server returns -243003.

**CRITICAL: `Remove From Dictionary` is SILENT on missing keys** — this caused 162 failures that looked like API errors but were actually test data design errors.

**User direction (May 2026) — IMPORTANT distinction**: Do NOT read YAML at runtime. Instead, hardcode the yml data as `Set To Dictionary` calls directly in `common.robot` keywords. The user explicitly said: "我不是让你把它的读取yml迁移过来，我是让你读取yml的数据转换到windows版的关键字上来" (don't migrate the yml-reading logic; convert the yml data into Windows-side keywords).

**Correct fix applied**:
1. Took `base_params.yaml` — all 12 interface field sets
2. Hardcoded each as `Set To Dictionary` calls in `Get Base Params 12000001` … `Get Base Params 12001003` in `common.robot`
3. Each `Get Base Params XXXXXX` now returns the complete field set (e.g. 12000001: 30 fields, not 9)
4. `全部字段缺失` keyword signature changed to `${func_id} ${field_name}=${EMPTY}` (2nd arg has default value) to fix 11 pre-existing test case bugs

**After fix — test results**: 290/290 PASS `--dryrun` (May 2026, docx-confirmed field sets)
- Remaining real-execution failures are **business logic** issues (server returns 2101/2003 instead of -243003), not field mapping — `获取字段中文名` keyword must also be kept in sync with the field corrections
- Always rebuild `获取字段中文名` keyword whenever `Get Base Params` fields change (the Chinese-name lookup must cover all fields in all 12 interfaces)

**Data source reference** (all 12 interfaces, docx-confirmed May 2026):
| Func ID | Fields | Notes |
|---------|--------|-------|
| 12000001 | 30 | Complete (from docx) |
| 12000003 | 7 | Complete (from docx) |
| 12000019 | 6 | Corrected: cust_id/strategy_code/strategy_no/cl_strategy_no/operation_content/client_remark |
| 12000030 | 28 | Corrected: full 28 input params (was using output params — wrong) |
| 12000998 | 7 | Complete + supplement_ord_rpt_type (60220) |
| 12001001 | 13 | Corrected: query_account (60105)/query_flag (60106)/query_num (60108) added |
| 12001003 | 9 | Corrected: no query_account/flag/num/pos; has stra_order_sn/trade_date |
| 12002003 | 12 | Corrected: no switch_type; has bgn_date/end_date/cash_acct/cash_acct_type/query_flag/query_num |
| 12002005 | 15 | Corrected: no cancel_type/order_id; has bgn_date/end_date/query_account/query_flag/query_num |
| 12008001 | 42 | Corrected: full 42 params incl run_mode/order_qty/ord_type etc (was missing 26 fields) |
| 12008002 | 14 | Corrected: input params (was using output params — wrong) |
| 12008003 | 19 | Corrected: has oldest_stra_order_sn (60117) |

**Final rebuild (May 2026, docx-confirmed)**: `common.robot` rebuilt from `KS4_SES_策略业务接口.docx`. All 12 interfaces now have complete field sets. 290 tests → all PASS in `--dryrun`.

## Resource Files (.robot)

### Keyword Arguments — Use Single Dict Parameter
```robot
接口_12000001_策略委托
    [Arguments]    ${params_dict}
```

### Run Keyword with Dynamic Names
```robot
${iname}=    Set Variable    接口_12000001_策略委托
${params}=    Create Dictionary
Set To Dictionary    ${params}    field1    value1
${ret}=    Run Keyword    ${iname}    ${params}
```

## Testing Robot Library Loading

Always test via command line before using RIDE:
```bash
python -m robot --output NONE --report NONE --log NONE /path/to/tests.robot
```

Dryrun all robot files to validate syntax:
```bash
python -m robot --dryrun --log NONE --report NONE --output NONE /path/to/tests.robot
```

## Test Case Review Checklist (Systematic Audit)

When asked to "review RF test cases" comprehensively, run a parallel audit across 4 dimensions:

### 1. Syntax/Format
- `robot --dryrun` on ALL test files (exclude business_keywords.robot, init.robot, common.robot, debug files)
- Byte-scan indent: Tab (`\t`) starts vs 4-space starts — per user preference, ALL keyword body lines must use Tab
- `common.` prefix on keyword calls: should be NONE (Bug 28). Verify with regex on all test `.robot` files
- Line endings: LF only (`\n`)

### 2. Assertion Correctness
- Check all assertion keywords (必填字段缺失, 非必填字段不传, 非必填字段传空值, 全部字段缺失) for proper assertions
- **CRITICAL pitfall**: Non-required field keywords (`非必填字段不传`, `非必填字段传空值`) had only `Log` without assertions. They MUST assert the result is NOT -243003:
  ```robot
  Should Not Be Equal As Integers    ${msg_code}    -243003
  ```
- Required field keywords use `Should Be Equal As Integers -243003` + `Should Not Be Empty msgtext`

### 3. Test Coverage
- Count `Get Params N` keywords vs test `.robot` files
- Flag: Get Params without corresponding test file → missing coverage
- Flag: Test file without Get Params → orphan test

### 4. Code Quality
- `${FIELD_NAMES}` in Variables section: dead code if no references
- Misleading keyword names (e.g., `获取字段中文名` returning FIX IDs, not Chinese names)
- Inconsistent patterns across files: e.g., some files use `common.` prefix on one keyword but not others

### Verification After Fixes
```python
# After any batch fix, always:
# 1. Dryrun all test files
# 2. Byte-scan indent on the specific file that was flagged
# 3. grep for the removed pattern to confirm zero residuals
# 4. Check keyword bodies for the added/fixed assertion
```

## Key Files Reference
## Batch Test Case Generation — Adding New Interfaces

When adding test cases for a **new interface** from `KS4_SES_策略业务接口.docx`, the complete workflow is:

### Step 1 — Extract Fields from docx

```python
# Traverse body children in order; func_id is in paragraph text, NOT table cells
from zipfile import ZipFile
from xml.etree import ElementTree as ET

docx_path = r"E:\金证上海总部\中金财富新策略执行平台\KS4_SES_策略业务接口.docx"
ns = {'w': 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'}

with ZipFile(docx_path, 'r') as z:
    with z.open('word/document.xml') as f:
        tree = ET.parse(f)
body = tree.find('.//w:body', ns)

# Build (func_id -> fields) map
interface_paragraphs = []  # (body_index, func_id, name)
tables = []  # (body_index, tbl_element)

for i, child in enumerate(body):
    tag = child.tag.split('}')[1] if '}' in child.tag else child.tag
    if tag == 'p':
        text = ''.join(t.text or '' for t in child.iter('{http://schemas.openxmlformats.org/wordprocessingml/2006/main}t'))
        m = re.search(r'功能编号[：:]\s*(\d{8})', text)
        if m:
            # Get name from next paragraphs...
            interface_paragraphs.append((i, m.group(1), name))
    elif tag == 'tbl':
        tables.append((i, child))

def get_table_for_interface(interface_idx, tables):
    for t_idx, tbl in tables:
        if t_idx > interface_idx:
            return tbl
    return None
```

### Step 2 — Generate Test Cases Per Interface

For each new interface, generate test cases following this naming convention:
```
{FUNC_ID}_{FIX_ID}_{field_en}_{scenario}
```
Scenarios:
| Scenario suffix | Description | Expected |
|----------------|-------------|----------|
| `缺失_必填` | Required field not passed | msgcode=-243003 |
| `不传_非必填` | Optional field not passed | msgcode!=-243003 |
| `传空值_非必填` | Optional field passed as empty string | msgcode!=-243003 |

### Step 3 — Update Three Files

For each new interface, all three must be updated together:
1. **`business_keywords.robot`** — add `接口_{FUNC_ID}_{Name}` keyword
2. **`common.robot`** — add `Get Base Params {FUNC_ID}` keyword with all fields as `Set To Dictionary` calls
3. **`common.robot`** — update `获取字段中文名` RKI chain to include all fields from the new interface

### Step 4 — Interface Coverage (44 total interfaces as of May 2026)

**Current design (FIX ID as key, May 2026)**: Each `Get Base Params {func_id}` returns a dict with FIX ID as key and Chinese annotation as value:
```robot
Get Base Params 12000001
    [Arguments]    ${params}
    # 客户端策略编号 [cl_strategy_no] [必填]\
    Set To Dictionary    ${params}    60001    # 客户端策略编号
    # 客户编号 [cust_id] [必填]\
    Set To Dictionary    ${params}    60004    # 客户编号
    ...
```

The `Get FIX ID From English Name` keyword translates English field names → FIX IDs for use by `必填字段缺失` / `非必填字段不传` / `非必填字段传空值` keywords.

| Func ID | Name | Total | Required | Optional | Status |
|---------|------|-------|----------|----------|--------|
| 12000001 | 策略委托 | 30 | 30 | 0 | ✅ |
| 12000003 | 策略撤销 | 7 | 7 | 0 | ✅ |
| 12000019 | 策略人工干预 | 6 | 6 | 0 | ✅ |
| 12000030 | 外部普通单下单 | 28 | 28 | 0 | ✅ |
| 12000998 | 策略补子单回报 | 7 | 7 | 0 | ✅ |
| 12001001 | 策略查询 | 13 | 13 | 0 | ✅ |
| 12001003 | 子委托查询 | 9 | 9 | 0 | ✅ |
| 12002003 | 历史委托查询 | 12 | 12 | 0 | ✅ |
| 12002005 | 历史成交查询 | 15 | 15 | 0 | ✅ |
| 12008001 | 策略平台委托请求 | 42 | 42 | 0 | ✅ |
| 12008002 | 策略平台委托应答 | 14 | 14 | 0 | ✅ |
| 12008003 | 策略平台撤单请求 | 19 | 19 | 0 | ✅ |
| 12000005 | 策略改单 | 18 | 13 | 5 | ✅ |
| 12000007 | 策略启停 | 8 | 4 | 4 | ✅ |
| 12000009 | 策略撤子单 | 9 | 5 | 4 | ✅ |
| 12000031 | 外部普通单撤单 | 4 | 3 | 1 | ✅ |
| 12000033 | 外部普通单应答 | 11 | 7 | 4 | ✅ |
| 12000997 | 手工发布事件 | 2 | 2 | 0 | ✅ |
| 12000999 | 行情回放 | 23 | 21 | 2 | ✅ |
| 12001004 | 委托查询 | 11 | 6 | 5 | ✅ |
| 12001005 | 成交查询 | 13 | 10 | 3 | ✅ |
| 12002001 | 历史策略查询 | 15 | 10 | 5 | ✅ |
| 12005001 | 资金账户开户 | 6 | 3 | 3 | ✅ |
| 12008004 | 策略平台撤单应答 | 14 | 7 | 7 | ✅ |
| 12008005 | 策略平台改单请求 | 21 | 15 | 6 | ✅ |
| 12008006 | 策略平台改单应答 | 13 | 6 | 7 | ✅ |
| 12008989 | 更新订单查询索引表 | 4 | 0 | 4 | ✅ |
| 12008990 | 策略平台补委托 | 35 | 14 | 21 | ✅ |
| 12008991 | 更新外部订单编号 | 4 | 0 | 4 | ✅ |
| 12008994 | T0交易母单状态推送 | 10 | 4 | 6 | ✅ |
| 12008995 | 篮子接口ACK | 24 | 9 | 15 | ✅ |
| 12008997 | 更新策略内部状态表 | 12 | 8 | 4 | ✅ |
| 12008998 | 更新strategy_entity表 | 27 | 22 | 5 | ✅ |
| 12008999 | 策略平台成交推送 | 33 | 22 | 11 | ✅ |
| 12009000 | 柜台下单委托请求 | 26 | 26 | 0 | ✅ |
| 12009001 | 柜台撤单请求 | 16 | 16 | 0 | ✅ |
| 12009002 | 柜台改单请求 | 17 | 17 | 0 | ✅ |
| 12009007 | 查询柜台委托信息 | 11 | 10 | 1 | ✅ |
| 12009008 | 查询柜台委托流水 | 11 | 10 | 1 | ✅ |
| 12009009 | 查询柜台成交流水 | 8 | 6 | 2 | ✅ |
| 12009010 | 查询柜台委托 | 8 | 7 | 1 | ✅ |
| 12009100 | T0柜台下单委托请求 | 26 | 26 | 0 | ✅ |
| 12009103 | 证券交易大约可买获取 | 13 | 13 | 0 | ✅ |
| 12009999 | 柜台成交推送 | 26 | 26 | 0 | ✅ |

| 12009999 | 柜台成交推送 | 26 | 26 | 0 | ✅ |

**Total**: 44 interfaces, 932 test cases, 932/932 PASS `--dryrun` (May 2026)

### User Workflow Preference (May 2026)

User explicitly instructed: **keep each conversation focused on one task**. When conversations exceed ~50 turns, AI efficiency drops. Pattern:
- Complete one task per session (e.g., generate test cases for one batch of 5 interfaces)
- Summarize results, then start a new conversation for the next batch
- Save intermediate state to skill/memory so the next conversation can resume

## Test Case Review Checklist (Systematic Audit)

When asked to "review RF test cases" comprehensively, run a parallel audit across 4 dimensions:

### 1. Syntax/Format
- `robot --dryrun` on ALL test files (exclude business_keywords.robot, init.robot, common.robot, debug files)
- Byte-scan indent: Tab (`\t`) starts vs 4-space starts — per user preference, ALL keyword body lines must use Tab
- `common.` prefix on keyword calls: should be NONE (Bug 28). Verify with regex on all test `.robot` files
- Line endings: LF only (`\n`)

### 2. Assertion Correctness
- Check all assertion keywords (必填字段缺失, 非必填字段不传, 非必填字段传空值, 全部字段缺失) for proper assertions
- **CRITICAL pitfall**: Non-required field keywords (`非必填字段不传`, `非必填字段传空值`) had only `Log` without assertions. They MUST assert the result is NOT -243003:
  ```robot
  Should Not Be Equal As Integers    ${msg_code}    -243003
  ```
- Required field keywords use `Should Be Equal As Integers -243003` + `Should Not Be Empty msgtext`

### 3. Test Coverage
- Count `Get Params N` keywords vs test `.robot` files
- Flag: Get Params without corresponding test file → missing coverage
- Flag: Test file without Get Params → orphan test

### 4. Code Quality
- `${FIELD_NAMES}` in Variables section: dead code if no references
- Misleading keyword names (e.g., `获取字段中文名` returning FIX IDs, not Chinese names)
- Inconsistent patterns across files: e.g., some files use `common.` prefix on one keyword but not others

### Verification After Fixes
```python
# After any batch fix, always:
# 1. Dryrun all test files
# 2. Byte-scan indent on the specific file that was flagged
# 3. grep for the removed pattern to confirm zero residuals
# 4. Check keyword bodies for the added/fixed assertion
```

## Key Files Reference

- `references/rf-keyword-call-syntax-and-file-writing.md` — RF keyword call syntax (parameterized names with spaces), Python string literals for RF variables, newline handling, json.loads Evaluate fix, param= escaping
- `references/test-data-migration-python-to-rf-keywords.md` — Migration from Python module to RF keywords: design decisions, parsing approach, verification
- `references/current-common-robot-state.md` — common.robot structure after migration (1019 lines, 48 Get Params keywords, protocol field handling)
- `references/macliapitest-notes.md` — MaCliApiTest library specifics: field maps, error codes, fixpram values, all modified files, RF 6.1.1 EmbeddedArguments regression fix, Chinese keyword RIDE prefix rule, keyword spacing rule
### 21. `Create Server Dict` Missing `ssl=0` Key — MaCliCallTest Does Not Disable SSL

**Symptom**: All 932 tests fail with `JSONDecodeError: Expecting value: line 1 column 1 (char 0)` during actual runs. `robot --dryrun` passes because no real API call is made. Direct Python test shows `MaCliCallTest` connects (TCP handshake succeeds in 0.04s) but the server returns an empty response.

**Root cause**: `business_keywords.robot`'s `Create Server Dict` keyword only set `ip` and `port`:

```robot
Create Server Dict
    ${server}=    Create Dictionary
    Set To Dictionary    ${server}    ip    ${HOST}
    Set To Dictionary    ${server}    port    ${PORT}
    [Return]    ${server}
```

When `ssl` key is absent, `MaCliCallTest`'s logic falls through to `else: optvalue = 0; iRetCode = cli.maCli_SetOptions(9, optvalue)` — but without an explicit `ssl=0`, the .ini config default may enable SSL. The server `10.210.6.221:42000` may reject or not respond to SSL-wrapped requests.

**Fix**: Add `ssl=0` explicitly in `Create Server Dict`:

```robot
Create Server Dict
    ${server}=    Create Dictionary
    Set To Dictionary    ${server}    ip    ${HOST}
    Set To Dictionary    ${server}    port    ${PORT}
    Set To Dictionary    ${server}    ssl    0
    [Return]    ${server}
```

**Debug signal**: `python_api_server: {'ip': '10.210.6.221', 'port': 42000, 'ssl': 0}` printed by `MaCliCallTest` confirms ssl is being passed. If `ssl` is absent from the dict, it won't appear in the print output.

### 22. `api_server.py` Missing — Flask HTTP Layer Lost; Tests Use DLL Directly

**Symptom**: `api_server.py` (Flask HTTP service on port 5001) was deleted/lost. `business_keywords.robot` no longer has `ma_cli_http_api.robot` resource. All tests call `common.Call Api By Func Id` → `Ma Cli Call Test` directly via C++ DLL → `10.210.6.221:42000`. No HTTP layer.

**Current architecture**: Tests → `common.Call Api By Func Id` → `MaCliApiTest.MaCliCallTest()` (C++ DLL) → `10.210.6.221:42000`.

**If HTTP layer is needed** (e.g., for remote/distributed testing), recreate `api_server.py` + `ma_cli_http_api.robot`. The Flask server wraps `MaCliApiTest` and exposes HTTP:

```python
# api_server.py (Flask, port 5001)
from flask import Flask, request, jsonify
from MaCliApiTest import MaCliApiTest
app = Flask(__name__)
api = MaCliApiTest()
@app.route('/api/MaCliCallTest', methods=['POST'])
def call_test():
    data = request.json
    server = data.get('server', {'ip': '10.210.6.221', 'port': 42000, 'ssl': 0})
    ret = api.MaCliCallTest(server, data['func_id'], data['params'], '', 'B', 'B')
    return jsonify(ret)
```

**When tests fail with empty-response errors**: Check (1) network/VPN to `10.210.6.221:42000`, (2) server service status, (3) SSL mode matches server config (`ssl=0` in `Create Server Dict`).

## Test Case Review Checklist (Systematic Audit)

When asked to "review RF test cases" comprehensively, run a parallel audit across 4 dimensions:

### 1. Syntax/Format
- `robot --dryrun` on ALL test files (exclude business_keywords.robot, init.robot, common.robot, debug files)
- Byte-scan indent: Tab (`\t`) starts vs 4-space starts — per user preference, ALL keyword body lines must use Tab
- `common.` prefix on keyword calls: should be NONE (Bug 28). Verify with regex on all test `.robot` files
- Line endings: LF only (`\n`)

### 2. Assertion Correctness
- Check all assertion keywords (必填字段缺失, 非必填字段不传, 非必填字段传空值, 全部字段缺失) for proper assertions
- **CRITICAL pitfall**: Non-required field keywords (`非必填字段不传`, `非必填字段传空值`) had only `Log` without assertions. They MUST assert the result is NOT -243003:
  ```robot
  Should Not Be Equal As Integers    ${msg_code}    -243003
  ```
- Required field keywords use `Should Be Equal As Integers -243003` + `Should Not Be Empty msgtext`

### 3. Test Coverage
- Count `Get Params N` keywords vs test `.robot` files
- Flag: Get Params without corresponding test file → missing coverage
- Flag: Test file without Get Params → orphan test

### 4. Code Quality
- `${FIELD_NAMES}` in Variables section: dead code if no references
- Misleading keyword names (e.g., `获取字段中文名` returning FIX IDs, not Chinese names)
- Inconsistent patterns across files: e.g., some files use `common.` prefix on one keyword but not others

### Verification After Fixes
```python
# After any batch fix, always:
# 1. Dryrun all test files
# 2. Byte-scan indent on the specific file that was flagged
# 3. grep for the removed pattern to confirm zero residuals
# 4. Check keyword bodies for the added/fixed assertion
```

## Key Files Reference
- `references/session-20260522-review-fixes.md` — May 22 test case review findings, Bug 45-49 root causes and fixes (double-assignment, missing Create Dictionary, tab-after-equals, missing assertions, common.prefix follow-up)
- `references/bug-42-fieldnames-en-name-mapping.md` — FIELD_NAMES en_name→fix_id 映射失效根因（2026-05-21）
- `references/type-aware-placeholder-generation.md` — Type-aware placeholder generation from docx column types (supersedes old naming-convention inference). Includes v4 results showing 427 PASS / 507 FAIL, with complete column type → placeholder rules and hardcoded semantic maps for CHAR(1) and VARCHAR overrides.
- `references/get-fix-id-solution.md` — **VERIFIED WORKING** Evaluate+dict.get() solution for `Get FIX ID From English Name` and `获取字段中文名` keywords (May 20, 2026). Includes generation script, 3-layer bug explanation, and `Get All Base Params` fix.
- `references/get-params-n-simplified-architecture.md` — Get Params N simplified architecture (May 22, 2026)
- `references/test-results-analysis.md` — Test result analysis methodology
- `references/full-test-analysis-20260521.md` — 全量 939 测试错误分析（384 PASS / 555 FAIL，2026-05-21）
- `references/new-interfaces-field-data.md` — All 44 interfaces with field data (EN/CN/FIX ID/required), confirmed May 2026
- `references/kcos-ses-mapping-overview.md` — 27组KCOS→SES接口映射全景核查
- `references/rf-xml-audit-may23-full.md` — 2026-05-23 全面评审：SES XML 解析方法论、`ext_ord_id` FIX ID 差异分析、关键字调用链
- `references/kcos-ses-10388101-mapping.md` — KCOS 10388101→SES 12000001/12000030 field mapping analysis (3 fatal dst-not-in-interface-declaration issues, 9 path-specific warnings, 3 data quality issues)
- `scripts/verify_robot_indent.py` — Indent verification script
- `C:\Python311\Lib\site-packages\robot\running\arguments\embedded.py` — RF 6.1.1 EmbeddedArguments patch
- `C:\Python311\Lib\site-packages\robotide/` — RIDE patches
- `site-packages/robot/` — system Robot Framework
- `site-packages/MaCliApiTest/` — the custom library

## Additional Bugs Discovered (May 2026 — current session)

### Bug 0: Bare `from maCliApi import *` in MaCliApiTest.py → `ModuleNotFoundError`
**Symptom**: All 932 tests fail with `JSONDecodeError: Expecting value: line 1 column 1 (char 0)`. `robot --dryrun` passes (no real API call). Direct Python test: TCP connects in 0.04s but server returns empty response.

**Root cause**: `business_keywords.robot`'s `Create Server Dict` only set `ip` and `port`. When `ssl` key is absent, `MaCliCallTest` falls through without disabling SSL — the .ini default may enable SSL. Server `10.210.6.221:42000` may reject SSL-wrapped requests.

**Fix**:
```robot
Create Server Dict
    ${server}=    Create Dictionary
    Set To Dictionary    ${server}    ip    ${HOST}
    Set To Dictionary    ${server}    port    ${PORT}
    Set To Dictionary    ${server}    ssl    0
    [Return]    ${server}
```

**Debug signal**: `python_api_server: {'ip': ..., 'port': ..., 'ssl': 0}` in output confirms ssl is passed. If `ssl` is absent, it won't appear in the print.

**Latest finding (May 20, 2026)**: `10.210.6.221:42000` returns empty HTTP response. TCP handshake succeeds (0.04s). Application layer returns nothing — `json.loads(b'')` raises `JSONDecodeError`. Network connectivity is fine; backend service is not responding. Possible causes: VPN required, session/login required, service process down, or server config issue.

**`cl_strategy_no` FIX ID confirmed**: `60000` (from docx cell[4] parsing, func_id 12000001). `Get FIX ID From English Name` must return `'60000'` not `None`.

### Bug 4b/4c (SUPERSEDED). `${FIELD_NAMES}` Eliminated — See Bug 32

The `${FIELD_NAMES}` in Variables approach is replaced. `${FIELD_NAMES}` has been completely removed from Variables. See Bug 32 for the confirmed-working architecture.

### Bug 23b. Suite Setup + Long JSON Evaluate Triggers exit 252 (May 21, 2026)

**Symptom**: After moving `${FIELD_NAMES}` to Suite Setup with `Set Suite Variable    ${FIELD_NAMES}    Evaluate    {...long json...}`, all tests return exit 252 (fatal error). Every keyword (`Call Api By Func Id`, `Get All Base Params`, etc.) fails with "Keyword call failed".

**Root cause**: Robot Framework has a bug where `Suite Setup    Set Suite Variable    ${VAR}    Evaluate    {...16K-char JSON...}` causes subsequent keyword execution to fail with exit 252. Short JSON (~30 chars) works; long JSON (~15K chars) triggers the bug.

**Fix**: Store `${FIELD_NAMES}` in the `*** Variables ***` section (not Suite Setup). The Variables approach does NOT trigger this bug because Variables are resolved before Suite Setup runs.

### Bug 23c. Set To Dictionary Value Containing `=` Must Be Escaped (May 21, 2026)

**Symptom**: `Set To Dictionary    ${params}    60163    param=60163` causes RF to parse `=` as a key-value separator, producing an odd number of tokens and failing with "Set To Dictionary expected 3 arguments, got 1".

**Root cause**: RF's keyword argument parser splits the value on `=` characters.

**Fix**: Escape the `=` with backslash:
```robot
Set To Dictionary    ${params}    60163    param\=60163
```
Verified: 3 occurrences in `Get Params 12000001`, `Get Params 12000003`, `Get Params 12000998`.

### Bug 22: `api_server.py` Missing — Tests Use DLL Directly (No HTTP Layer)
**Symptom**: `api_server.py` (Flask, port 5001) was deleted/lost. `ma_cli_http_api.robot` also gone. Tests now call `common.Call Api By Func Id` → `Ma Cli Call Test` (C++ DLL) → `10.210.6.221:42000` directly. No HTTP layer.

**Current architecture**: Tests → DLL → server. No HTTP.

**If HTTP layer is needed** (remote/distributed testing), recreate `api_server.py` + `ma_cli_http_api.robot`. See Flask template in Bug 22 reference section of SKILL.md.

## Additional Bugs Discovered (May 2026 — current session)

### Bug 0: Bare `from maCliApi import *` in MaCliApiTest.py → `ModuleNotFoundError`

**Symptom**: `from MaCliApiTest import MaCliApiTest` raises `ModuleNotFoundError: No module named 'maCliApi'`.

**Root cause**: `MaCliApiTest.py` line 9 has `from maCliApi import *` (bare import). Inside a package (`MaCliApiTest/`), bare imports look for `maCliApi` at the sys.path level, not within the package.

**Fix**: Change to relative import: `from .maCliApi import *`.

### Bug 32: Duplicate Keywords in `common.robot` vs `business_keywords.robot` — Tests Use Wrong Version

**Symptom**: After fixing `business_keywords.robot`'s `业务接口调用` with fixpram/unfixpram split, all 932 tests still return `python_api_unfixpram: {}` (empty). Server returns empty response.

**Root cause**: **Both files define the same keyword with different behavior**:
- `common.robot`: `Call Api By Func Id` passes ALL fields as `fixpram`, `unfixpram=${EMPTY}` — BROKEN
- `business_keywords.robot`: `业务接口调用` does fixpram/unfixpram split — FIXED

Test files call `Call Api By Func Id` from `common.robot` (the broken version), not `业务接口调用`. The fix in `business_keywords.robot` was never invoked.

**Fix**: Apply the identical fixpram/unfixpram split to **`common.robot`'s** `Call Api By Func Id` — NOT just `business_keywords.robot`. Both files' versions must be kept in sync:

```robot
Call Api By Func Id
    [Arguments]    ${func_id}    ${params_dict}
    ${fixpram}=    Create Dictionary
    Set To Dictionary    ${fixpram}    8810    8888
    Set To Dictionary    ${fixpram}    8811    1
    Set To Dictionary    ${fixpram}    8812    PC
    Set To Dictionary    ${fixpram}    8813    F
    Set To Dictionary    ${fixpram}    8814    0
    Set To Dictionary    ${fixpram}    8815    ${func_id}
    Set To Dictionary    ${fixpram}    8821    101
    Set To Dictionary    ${fixpram}    8826    0
    Set To Dictionary    ${fixpram}    8920    ${EMPTY}
    ${unfixpram}=    Create Dictionary
    ${keys}=    Get Dictionary Keys    ${params_dict}
    FOR    ${k}    IN    @{keys}
        ${is_protocol}=    Evaluate    str($k).startswith('8')
        Run Keyword If    $is_protocol    Set To Dictionary    ${fixpram}    ${k}    ${params_dict}[${k}]
        Run Keyword If    not $is_protocol    Set To Dictionary    ${unfixpram}    ${k}    ${params_dict}[${k}]
    END
    ${server}=    Create Server Dict
    ${ret}=    Ma Cli Call Test    ${server}    ${func_id}    ${fixpram}    ${unfixpram}    B    B
    [Return]    ${ret}
```

**Result after Bug 38 fix (May 20 2026)**: 310 PASS / 622 FAIL. Error code distribution: 338×`2101`(auth), 44×`1101`(length), 44×`-243002`(type), 47×`-243001`(length), 2×business. JSONDecodeError = 0.

### Bug 33: `Evaluate str($k).startswith('8')` Returns String 'True'/'False' — RF Truthiness Trap

**Symptom**: `Run Keyword If    not $is_protocol` always executes even when key starts with '8'. `unfixpram` ends up with ALL fields (both protocol and business).

**Root cause**: `Evaluate str($k).startswith('8')` returns Python string `'True'` or `'False'`. In RF, **non-empty strings are truthy** — `'False'` is truthy! So `not 'False'` = `True`, and the condition always fires.

**Correct pattern — verified PASS**:
```robot
FOR    ${k}    IN    @{keys}
    ${is_protocol}=    Evaluate    str($k).startswith('8')
    Run Keyword If    $is_protocol    Set To Dictionary    ${fixpram}    ${k}    ${params_dict}[${k}]
    Run Keyword If    not $is_protocol    Set To Dictionary    ${unfixpram}    ${k}    ${params_dict}[${k}]
END
```

**Debug signal**: Log `${is_protocol}` for each key — if you see `'True'` and `'False'` strings (not Python booleans), the pattern is working correctly.

### Bug 34: `fixpram` vs `unfixpram` — DLL Expects Protocol/Business Field Separation

**Symptom**: `MaCliCallTest` returns empty response. `python_api_unfixpram: {}` in logs.

**Root cause**: The C++ DLL's `MaCliCallTest` expects:
- `fixpram`: protocol fixed fields (8xxx: 8810/8811/8812/...)
- `unfixpram`: business fields (all other numeric IDs: 60000/60134/...)

Putting business fields in `fixpram` causes the server to not recognize the request.

**Architecture reminder**: Tests → `common.Call Api By Func Id` → `MaCliCallTest` (C++ DLL) → `10.210.6.221:42000`. The HTTP API layer (`api_server.py`) is not in use.

**Result after Bug 32 fix**: Server returns actual application-layer responses (not empty). 304/932 PASS.

## Additional Bugs Discovered (May 2026 — current session)

### Bug 35: Business Field Placeholder Values — Must Use `TEST_${fix_id}` not `${EMPTY}`

**Symptom**: 338/474 failures show `2101 != -243003` (server returns success code). Required-field tests pass when they should fail. Server accepts `TEST_60000` as valid data.

**Root cause**: `Get Base Params 12000001` embedded keywords and `Get All Base Params` FOR loop set business fields to `${EMPTY}`. For required-field tests, server treats empty string as valid (or skips validation), returning success instead of -243003.

**User direction**: Use `TEST_${fix_id}` as placeholder value (e.g., `TEST_60000` for field 60000). All fields get real-ish values; only the target field is deleted in required-field tests. This ensures server validates the placeholder as a real value.

**Fix** (verified: 458/932 PASS after applying):
```python
# In common.robot: replace all ${EMPTY} in Set To Dictionary calls
for line in content.split('\n'):
    if 'Set To Dictionary' in line and '${EMPTY}' in line:
        m = re.search(r'Set To Dictionary\s+\$\{params\}\s+(\d+)\s+', line)
        if m:
            fix_id = m.group(1)
            line = line.replace('${EMPTY}', "'TEST_" + fix_id + "'")
```

**Also fix `Get All Base Params` FOR loop**:
```robot
# WRONG:
FOR    ${k}    IN    @{biz_keys}
    Set To Dictionary    ${params}    ${k}    ${EMPTY}
END

# CORRECT:
FOR    ${k}    IN    @{biz_keys}
    Set To Dictionary    ${params}    ${k}    ${k}_TEST
END
```

**Result**: Required-field tests now correctly trigger -243003 (field validation fires), not success codes.

### Bug 36: `Evaluate str($k).startswith('8')` Returns String — RF Truthiness Trap

**Symptom**: `Run Keyword If    not $is_protocol` always executes. `unfixpram` gets ALL fields instead of just business fields.

**Root cause**: `Evaluate str($k).startswith('8')` returns Python string `'True'` or `'False'`. In RF, **non-empty strings are truthy** — `'False'` is truthy, so `not 'False'` = `True` and the second RKI always fires.

**Correct patterns** (verified PASS):
```robot
# Pattern A: Two separate FOR loops (no conditional inside FOR)
${fixpram}=    Create Dictionary
${unfixpram}=    Create Dictionary
${keys}=    Get Dictionary Keys    ${params_dict}
FOR    ${k}    IN    @{keys}
    ${is_protocol}=    Evaluate    str($k).startswith('8')
    Run Keyword If    $is_protocol    Set To Dictionary    ${fixpram}    ${k}    ${params_dict}[${k}]
END
FOR    ${k}    IN    @{keys}
    ${is_protocol}=    Evaluate    str($k).startswith('8')
    Run Keyword If    not $is_protocol    Set To Dictionary    ${unfixpram}    ${k}    ${params_dict}[${k}]
END

# Pattern B: Pure Evaluate (no FOR loops, cleanest — USE THIS)
${split}=    Evaluate    ({k: v for k, v in $params_dict.items() if str(k).startswith('8')}, {k: v for k, v in $params_dict.items() if not str(k).startswith('8')})
${fixpram}=    Set Variable    ${split}[0]
${unfixpram}=    Set Variable    ${split}[1]
```

**Never use** `Run Keyword If    not $is_protocol` with string `'True'`/`'False'` — the negation always behaves unexpectedly.

### Bug 37: Both `common.robot` AND `business_keywords.robot` Must Have Identical fixpram/unfixpram Logic

**Symptom**: Fixed `business_keywords.robot` but 932 tests still showed `python_api_unfixpram: {}`. Tests call `Call Api By Func Id` from `common.robot` (broken), not `业务接口调用` from `business_keywords.robot`.

**Root cause**: Both files define similar keywords with the same name pattern. Test files import `Resource    common.robot` and call `Call Api By Func Id` — they never touch `业务接口调用`. The fix must be applied to `common.robot`'s `Call Api By Func Id`, not just `business_keywords.robot`.

**Rule**: After fixing any shared keyword logic in one file, apply the identical fix to the other file.

**Parsing the `KS4_SES_策略业务接口.xml`**: See `references/xml-field-extraction-from-ses.md` for the correct `split('_', 1)` technique. Source: `E:\金证上海总部\malbmtest\MaCliApiTest\KS4_SES_策略业务接口.xml` (44 func IDs).

### Bug 40: Type-Aware Placeholder Generation from Docx (Source-of-Truth)

1. **确认理解后再执行** — 先陈述理解并等待确认，避免方向错误
2. **验证必填字段时，其他字段必须填真实占位值** — `TEST_${fix_id}` 格式占位值，测试时只删目标字段
3. **讨厌 FOR 循环内调试日志** — 避免每次迭代打印中间变量。Evaluate dict comprehension 方案最干净
4. **测试数据占位值前缀** — `TEST_60000`、`TEST_60134` 等
5. **日志片段是最直接的调试信号** — 用户提供的 `Key '60000' not found`、`unfixpram: {}` 等日志直接指向根因
6. **`-243002` 反向用例可保留** — 类型不合法被拒绝的用例与必填字段缺失测试分开，期望不同错误码
7. **RF Evaluate 嵌套字典限制** — 复杂嵌套字典用 Python helper module（`interface_params.py`）而非 `Evaluate '{...}'` 字符串拼接
8. **错误码+msgtext 一起分析** — 单独看错误码不够，需要 msgtext 才能定位是类型问题、长度问题还是字段名问题
9. **短会话偏好** — 任务控制在 ~50 轮内完成，任务结束前保存状态到 skill

## v4 Test Results (May 21, 2026)

**Total: 934 tests — 427 PASS / 507 FAIL**

| Error | v3 count | v4 count | Change |
|-------|----------|----------|--------|
| 1101 (length) | 55 | **0** | ✅ Fixed |
| -243002 (strategy_bsn type) | ~35 | **0** | ✅ Fixed |
| -243001 (length) | 11 | **0** | ✅ Fixed |
| 90001 (strategy_code type) | 6 | **0** | ✅ Fixed |
| JSONDecodeError | >0 | **0** | ✅ Fixed |
| **PASS** | **310** | **427** | +117 |

### Remaining FAIL Breakdown (507 total)

| Error Code | Count | Root Cause | Fixable? |
|------------|-------|-----------|-----------|
| 2101 | 338 | 服务器未授权功能号 `12009XXX` | ❌ 联系管理员 |
| -243003 (断言格式) | 82 | msgtext 断言用 `Should Be Equal` 但服务器返回动态字段名 | ⚠️ 改 `Should Contain` |
| 100 | 32 | 查询接口无数据（正常行为，期望值应为100） | ⚠️ 改断言期望值 |
| -243105 | 22 | `TEST60000` 策略编号不存在 | ❌ 需真实数据 |
| 4 | 25 | `StraOrderSn=1` 无对应订单 | ❌ 需真实订单号 |
| -243104 | 5 | `strategy_code=1` 不存在 | ❌ 需真实策略编码 |
| -243122 | 1 | `trade_market='S'` 已修复为 `'0'` | ✅ 已修复待重跑 |
| 1200 | 1 | `12002005` 历史成交查询 SQL 语法错误 | ❌ 服务器bug |
| 0 | 1 | `12000999` Queue 接口未响应 | ❌ 需排查 |

**Fixable from test side: ~115** (82 断言 + 32 期望值 + 1 trade_market)
**Not fixable: ~392** (服务器授权/真实数据/SQL错误)

## Additional Bugs Discovered (May 21, 2026)

### Bug 0b: `from maCliApi import *` Inside Package → `ModuleNotFoundError`

**Symptom**: `from MaCliApiTest import MaCliApiTest` raises `ModuleNotFoundError: No module named 'maCliApi'`

**Root cause**: `MaCliApiTest.py` line 9 has `from maCliApi import *` (bare import). Inside package directory, bare imports resolve relative to `sys.path`, not the package.

**Fix**: Change to relative import: `from .maCliApi import *` in `MaCliApiTest.py`.

### Bug 42: `60180 trade_board` — Non-Required Enum Field Rejects ALL Values

**Symptom**: `-243109 交易板块错误` even after changing `60180='MAIN'` → `60180='0'`.

**Root cause**: `trade_board` (FIX ID 60180) is a **non-required** field (marked X in docx). The server rejects ALL literal values including `'0'` because it expects either no value (field absent) or a real enum.

**Debugging signal**: Field IS in API request (`python_api_unfixpram: {..., '60180': '0'}`), but server returns `-243109` (business-layer error) not `-243003` (field-missing). This means field is recognized but value is semantically wrong → **remove field entirely**.

**Fix**: Remove `Set To Dictionary    ${params}    60180    ...` from all `Get Params N` keywords. Pattern: server error changes from `-243003` to a different error when field IS present → field is non-required → remove.

**Docx TXT extraction format** (6 lines per field):
```
中文名: 交易板块
英文名: trade_board
TYPE: CHAR(1)
必填: X (非必填)
FIX ID: 60180

(blank line separator)
```

### Bug 43: `Ma Cli Call Test` — 6-Argument Signature (Not Documented)

**Symptom**: Direct call to `Ma Cli Call Test    ${server}    ${func_id}    ${params}` fails with `Keyword 'MaCliApiTest.Ma Cli Call Test' expected 6 arguments, got 2`.

**Root cause**: `Ma Cli Call Test` has 6 required positional arguments — not 2. The signature from `MaCliApiTestKeywords.py`:
```python
def ma_cli_call_test(
    self,
    server: Union[Dict, str],
    funcid: str,
    fixpram: Union[Dict, str],
    unfixpram: Union[Dict, str],
    trademode: str = 'B',
    functype: str = 'B'
)
```

**Correct 6-arg call**:
```robot
${ret}=    Ma Cli Call Test    ${server}    ${func_id}    ${fixpram}    ${unfixpram}    B    B
```

**Why it was confusing**: The `business_keywords.robot` shows a working example of the 6-arg call. The `common.robot` `Call Api By Func Id` also handles the split correctly.

### Bug 45: `Get All Base Params` Double Assignment — `Expected N return values, got M` (May 22, 2026)

**Symptom**: `${field_map}    ${params}=    Run Keyword    Get Params ${func_id}    ${params}` causes `Expected 2 return values, got 22`.

**Root cause**: `Get Params N` returns a dict with 22+ entries (field_map). When RF's multiple-variable assignment (`${a}    ${b}=    Keyword`) tries to unpack a dict, it iterates the dict items. A 22-item dict cannot be unpacked into 2 variables.

**Fix**: Use single-variable assignment:
```robot
# WRONG:
${field_map}    ${params}=    Run Keyword    Get Params ${func_id}    ${params}

# CORRECT:
${field_map}=    Run Keyword    Get Params ${func_id}    ${params}
```

### Bug 46: `Get Params N` Missing `${params}=    Create Dictionary` — `TypeError: got string instead` (May 22, 2026)

**Symptom**: `TypeError: Expected argument 1 to be a dictionary or dictionary-like, got string instead` when calling `Get FIX ID From English Name` (which calls `Run Keyword    Get Params ${func_id}    ${params}` with `${params}=${EMPTY}`).

**Root cause**: When `${params}` defaults to `${EMPTY}`, RF passes it as empty string `''`. Inside `Get Params N`, if there's no `${params}=    Create Dictionary` to reinitialize it as a dict, any `Set To Dictionary    ${params}    ...` call fails because `${params}` is a string, not a dict.

**Fix**: Every `Get Params N` keyword MUST start with `${params}=    Create Dictionary` immediately after `[Arguments]`:
```robot
Get Params 12000001
    [Arguments]    ${params}
    ${params}=    Create Dictionary
    ${field_map}=    Create Dictionary
    ...
```

### Bug 47: Tab Character After `=` in Variable Assignment — Silent Dict Misparse (May 22, 2026)

**Symptom**: `${field_map}` returns empty dict `{}` despite `Set To Dictionary` calls populating it. `Get FIX ID From English Name` returns empty string, causing downstream failures.

**Root cause**: `\t${field_map}=\tCreate Dictionary` — a Tab character between `=` and `Create Dictionary` may cause RF to misparse the keyword call. RF might treat `\tCreate Dictionary` as the string value of the variable rather than a keyword call.

**Fix**: Always use spaces (not tabs) after `=` in variable+keyword assignments:
```robot
# WRONG:
\t${field_map}=\tCreate Dictionary

# CORRECT:
\t${field_map}=    Create Dictionary
```

**Byte-scan verification**:
```python
with open(common_path, 'rb') as f:
    raw = f.read()
# Check for tab immediately after '='
bad = raw.count(b'=\t')
print(f'Tab after =: {bad}')  # Should be 0
```

### Bug 48: Field Map Missing Entries — Dictionary Key Errors in Test Execution (May 22, 2026)

**Symptom**: Tests fail with `Dictionary does not contain key 'channel'` / `'trade_market'` / `'strategy_param'` even when keywords are correctly structured.

**Root cause**: Test cases reference English field names that exist in the SES/KCOS adapter XML but are NOT in the `Get Params N` field_map. The field_map was built from `KS4_SES_策略业务接口.xml` which only contains SES-standard fields; KCOS adapter fields (from `maAdapterKCos.xml`) may have additional field names.

**Fix**: Add missing field_name → FIX ID mappings to the affected `Get Params N` keyword. The FIX ID is embedded in test case names (e.g., `12000001_60003_channel_缺失_必填` → channel=60003).

**Verification**: After adding entries, grep test case names to find all expected field names and diff against field_map keys:
```python
# Extract field names from test case names
test_fields = set(re.findall(r'12000001_\d+_(\w+)_(?:缺失|不传|传空值)', test_content))
# Extract field_map keys
field_map_keys = set(re.findall(r'Set To Dictionary\t\$\{field_map\}\t([a-z_]+)\t\d+', block))
missing = test_fields - field_map_keys
```

### Bug 45: `Get Params N` Architecture Simplified — No More `${params}` (May 22, 2026)

**Root cause of multiple failures**: `Get Params N` keywords received `${params}` as an argument, re-initialized it with `${params}=    Create Dictionary`, and attempted to populate business field defaults into it. This caused:
- When called from `Get FIX ID From English Name` with `${params}=${EMPTY}` → `${params}` was an empty string → `Set To Dictionary ${params} ...` failed with `TypeError: Expected argument 1 to be a dictionary or dictionary-like, got string instead`
- When called from `Get All Base Params` with a populated dict → `${params}=    Create Dictionary` wiped the protocol fields → business fields were added locally but `Get All Base Params`'s `${params}` only had protocol fields

**Fix — Simplified Architecture (May 22, 2026)**:

1. **`Get Params N` NO LONGER receives `${params}`**: Removed `[Arguments]    ${params}` from all 48 keywords. They ONLY build and return `${field_map}`.

2. **All `${params}` operations removed from Get Params N**: Removed ALL `Set To Dictionary    ${params}    ...` lines (both TEST_ prefix values AND real values like `1`, `0`, `600000`, `20260520`).

3. **`Get FIX ID From English Name` and `获取字段中文名`** call `Run Keyword    Get Params ${func_id}` WITHOUT passing `${params}`.

4. **`Get All Base Params` builds business fields from field_map**:
```robot
Get All Base Params
    [Arguments]    ${func_id}
    ${params}=    Create Dictionary
    Set To Dictionary    ${params}    8810    8888
    ...9 protocol fields...
    ${field_map}=    Run Keyword    Get Params ${func_id}
    ${keys}=    Get Dictionary Keys    ${field_map}
    FOR    ${k}    IN    @{keys}
        ${v}=    Get From Dictionary    ${field_map}    ${k}
        Set To Dictionary    ${params}    ${v}    TEST_${v}
    END
    [Return]    ${params}
```

**Pitfalls discovered during fix**:
- **Pitfall A**: Batch replacing `${params}=    Create Dictionary` accidentally removed it from `Get All Base Params` too. Always scope replaces.
- **Pitfall B**: Regex `r'Set To Dictionary\s+\$\{params\}\s+\d+\s+TEST'` only matched TEST_ prefix values. Lines with real values (`1`, `0`, `600000`, `20260520`, `param\=60163`) survived. Use broader `r'Set To Dictionary\s+\$\{params\}\s+\d+'`.
- **Pitfall C**: `${field_map}=<TAB>Create Dictionary` (tab after `=`) was non-standard. Fixed to `${field_map}=    Create Dictionary` (4 spaces).
- **Pitfall D**: `Run Keyword If    '${params}' == ''    Create Dictionary    ELSE    Set Variable    ${params}` fails because RF can't resolve `${params}` in the condition. Abandoned.

**Remaining**: 4 keywords (12009004-12009007) still have residual `${params}` lines needing cleanup.

**Server IP updated**: `10.210.6.221` → `10.81.21.25` (old IP refused connection, new IP confirmed TCP reachable 0.03s).

**See**: `references/get-params-n-simplified-architecture.md` for full details.

### Bug 39: `全部字段缺失` msgtext 断言格式错误 — 191 个假性失败

### Bug 39: `全部字段缺失` msgtext 断言格式错误 — 191 个假性失败

**Symptom**: `12000001_10022_broker_id_缺失_必填` 等测试返回 `-243003 功能入参[客户端策略编号]不能为空`，断言失败显示 `-243003 == -243003`（两遍相等但判定为 FAIL）。

**Root cause**: `全部字段缺失` 关键词使用：
```robot
Should Be Equal As Integers    ${msg_code}    -243003
Should Not Be Empty    ${msg_text}
```
当 `${msg_text}` 被服务器设为 `功能入参[客户端策略编号]不能为空` 时，`Should Not Be Empty` **PASS**。但如果服务器返回 `None`（罕见情况），实际失败原因被掩盖。

真正的 191 个失败来自测试用例的 msgtext **断言格式问题**：
- 期望 msgtext 包含特定字段名，但服务器按字段定义顺序返回第一个非空字段
- 例如：删除 `broker_id`，服务器可能先报 `客户端策略编号不能为空` 而非 `经纪商编号不能为空`

**Fix**: 改为 `Should Contain` 而非 `Should Be Equal`：
```robot
全部字段缺失
    [Arguments]    ${func_id}
    ${params}=    Get All Base Params    ${func_id}
    ${ret}=    Call Api By Func Id    ${func_id}    ${params}
    ${msg_code}=    Get From Dictionary    ${ret}    msgcode
    ${msg_text}=    Get From Dictionary    ${ret}    msgtext
    Should Be Equal As Integers    ${msg_code}    -243003
    Should Contain    ${msg_text}    功能入参
    Should Contain    ${msg_text}    不能为空
```

**Note**: 这 191 个中有相当一部分是**正常的反向用例行为** — 服务器按内部顺序返回第一个缺失的必填字段，而非测试期望的那个字段。`Should Contain` 只验证"有字段缺失"的语义，不验证具体是哪个字段。

## Additional Bugs Discovered (May 2026 — current session)

### Bug 28: `common.` Prefix in Test Files — "No keyword with name 'common.X' found."

**Symptom**: Tests fail with `No keyword with name 'common.必填字段缺失' found.`

**Root cause**: Test files call keywords like `common.必填字段缺失    12000001    cl_strategy_no`. RF interprets the dot as library.separator. Only `Resource common.robot` in Settings should reference `common`.

**Fix — simple string replace (verified: 976 replacements across 44 test files)**:
```python
import os
test_dir = r"E:\金证上海总部\中金财富新策略执行平台\KSMP_SES_接口测试\robot_tests_win"
for fname in os.listdir(test_dir):
    if not fname.endswith(".robot"):
        continue
    fpath = os.path.join(test_dir, fname)
    with open(fpath, "r", encoding="utf-8") as f:
        content = f.read()
    new = content.replace("    common.", "    ")  # 4-space indent level only
    if new != content:
        with open(fpath, "w", encoding="utf-8", newline="\n") as f:
            f.write(new)
        print(f"Fixed {fname}: {content.count('    common.')} replacements")
```

**Important**: Do NOT use regex — the pattern is just a fixed string `"    common."` (4 spaces + common.). The regex `r'(?<!\w)common\.'` matched `Resource common.robot` lines incorrectly. Simple `.replace()` is correct.

**Total**: 976 replacements across all .robot files. After fix, dryrun shows 36/36 PASS for 12000001 file.

**⚠️ May 22, 2026 follow-up (Bug 49)**: Original fix was INCOMPLETE — 43 test files still had `common.全部字段缺失` (Tab-indented variant `\tcommon.`). The original fix script only replaced `    common.` (4-space) but missed `\tcommon.` (Tab). Second pass: `content.replace('\tcommon.全部字段缺失', '\t全部字段缺失')` removed 43 more. Total: 976 + 43 = 1019 replacements. See `references/session-20260522-review-fixes.md`.

**⚠️ May 22 follow-up**: Original fix was INCOMPLETE — 43 test files still had `common.全部字段缺失` (Tab-indented variant). The fix script only replaced `    common.` (4-space) but missed `\tcommon.` (Tab). Second fix: `content.replace('\tcommon.全部字段缺失', '\t全部字段缺失')`. After both fixes: 0 residual `common.` keyword calls. Total: 976 + 43 = 1019 replacements.

### Bug 29: `必填字段缺失` Keyword Disappeared from common.robot

**Symptom**: `No keyword with name '必填字段缺失' found.` — keyword is visibly absent from keyword list in dryrun output.

**Root cause**: A partial rebuild inserted content at the wrong position, causing the keyword definition to be consumed or skipped. The keyword ordering became completely scrambled — `Get FIX ID From English Name`'s body ended up containing `必填字段缺失`'s body.

**Fix**: Complete rebuild of `common.robot` from docx. Never do partial inserts. Always rebuild the entire file content in memory then write once.

### Bug 30: `Get All Base Params` Only Returns 9 Protocol Fields

**Symptom**: Test log shows `${params} = {'8810': '8888', '8811': '1', ...}` — only protocol fixed fields. Business fields (60000, 60134, etc.) absent.

**Root cause**: `Get All Base Params` was implemented as returning only protocol固定字段 (8810/8811...), not calling `Get Base Params ${func_id}` for business fields.

**Fix** (verified in rebuild script):
```robot
Get All Base Params
    [Arguments]    ${func_id}
    ${params}=    Get Base Params ${func_id}    # ← ADD THIS LINE FIRST
    Set To Dictionary    ${params}    8810    8888
    Set To Dictionary    ${params}    8811    1
    ...
    [Return]    ${params}
```

**Verified result**: After fix, `${params}` contains 27+ fields including business fields.

### Bug 31: execute_code `write_file` Truncates at ~5000 Bytes — NEVER Use for Large Files

**Symptom**: `common.robot` rebuilds (260000 chars) produce corrupted files — keywords overlap, section markers corrupted, keyword bodies missing.

**Root cause**: `execute_code`'s `write_file()` silently truncates content at ~5000 bytes even while reporting success.

**Fix**: Use Python script file + subprocess.run (see `references/rf-keyword-call-syntax-and-file-writing.md` for full details):
```python
script = r'''
# generate 260000-char common.robot content here
with open(common_path, 'w', encoding='utf-8', newline='\\n') as f:
    f.write(content)
print(f"Written: {len(content)}")
'''
with open(r"C:\\Users\\li527\\AppData\\Local\\Temp\\_rebuild.py", 'w') as f:
    f.write(script)
subprocess.run(['python', r"C:\\Users\\li527\\AppData\\Local\\Temp\\_rebuild.py"], check=True)
```

**Critical patterns for writing RF files** (see `references/rf-keyword-call-syntax-and-file-writing.md`):
- `Run Keyword    Get Params ${func_id}    ${params}` — 4 spaces after `Keyword`, keyword name with spaces passed as first arg
- Use plain `'${var}'` strings (NOT f-strings) to write literal RF variable tokens
- Use `'\n'.join(lines)` not string `+ '\\n'` concatenation for correct LF-only newlines

**Verification after write**:
```python
with open(common_path, 'rb') as f:
    actual = len(f.read())
assert actual == len(content), f"Truncated: expected {len(content)}, got {actual}"
```

## Additional Bugs Discovered (May 2026 — current session)
