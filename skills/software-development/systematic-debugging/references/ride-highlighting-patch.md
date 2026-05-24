# RIDE highlighting.py — Secondary Crash Patch

## Problem

RIDE (robotide) ships a bundled Robot Framework in `robotide/lib/robot/` which may differ in version from the system-installed RF. When a test library import fails inside RIDE's background subprocess:

1. `_report_adding_keyword_failed()` is called
2. It tries to log via `LOGGER.write()` → `VerboseOutput._stderr.error()`
3. `_stderr.stream` is `None` because `sys.__stderr__` is `None` in a non-TTY subprocess
4. `_write()` calls `self.stream.write(...)` → `'NoneType' object has no attribute 'write'`
5. **This secondary crash masks the real library import error**

The real error (e.g. `DataError`, import failure) never surfaces, making debugging impossible.

## File to Patch

`C:\Python311\Lib\site-packages\robotide\lib\robot\output\console\highlighting.py`

## Full Patch

Apply these three changes:

### 1. `__init__` — preserve self.stream, fix _get_highlighter call

The `__init__` should store `self.stream` as-is (possibly None), but pass a non-None fallback to `_get_highlighter`:

```python
def __init__(self, stream, colors='AUTO'):
    self.stream = stream
    self._highlighter = self._get_highlighter(
        stream if stream is not None else sys.__stdout__, colors
    )
```

### 2. `write()` — guard BEFORE console_encode call (THE CRITICAL FIX)

The crash happens HERE — `console_encode(text, stream=None)` calls `getattr(None, 'encoding', None)` internally, raising AttributeError **before** `_write` is even called. Add the guard **before** calling `console_encode`:

```python
def write(self, text, flush=True):
    if self.stream is None:
        return
    self._write(console_encode(text, stream=self.stream))
    if flush:
        self.flush()
```

### 3. `_write()` — guard at start

```python
def _write(self, text, retry=5):
    if self.stream is None:
        return
    # ... rest of method (original retry/IOError logic)
```

### 4. `flush()` — guard at start

```python
def flush(self):
    if self.stream is not None:
        self.stream.flush()
```

**Why the `write()` guard is the critical fix:** `console_encode` internally calls `getattr(stream, 'encoding', None)` — if stream is None, this raises AttributeError **before** `_write` is ever reached. The `_write` guard alone is insufficient; you must guard at `write()` as well.

## Verification

After patching, launch RIDE and load the test library. The GUI should:
1. Open without crashing
2. Show the real library import error (if any) in the console output
3. The GUI itself functions normally regardless of library import status

## Background

- RIDE runs library imports in a background subprocess (non-TTY)
- Bundled RF version: check `robotide/lib/robot/version.py` → `ROBOT_VERSION`
- System RF version: `import robot; print(robot.version.VERSION)`
- Version mismatch is common and usually harmless — but logging infrastructure fails

## Robot Framework Tokenizer — [Documentation] Spacing Rule

**Symptom:** `[Documentation]` line is tokenized as `KEYWORD` instead of a documentation setting. All documentation and keywords appear to work, but `Run Keyword` calls fail with wrong argument counts.

**Root cause:** Robot Framework's lexer requires **exactly 4 spaces** after `[Documentation]` to recognize it as a documentation setting token. 1-3 spaces after `[Documentation]` causes the lexer to treat it as a regular keyword.

**Correct:**
```
    [Documentation]    This is the doc text    # 4 spaces after [Documentation]
```

**Incorrect (treated as KEYWORD):**
```
    [Documentation] This is the doc text        # 1 space — WRONG
    [Documentation]    This is doc text         # 3 spaces — WRONG
```

**Fix:** Ensure all `[Documentation]` lines in `.robot` files have exactly 4 spaces between `[Documentation]` and the text. This applies to test case documentation, keyword documentation, and any `Documentation` setting in the Settings section.

## DotDict JSON Serialization in Dynamic API Libraries

**Symptom:** `TypeError: Expected argument 1 to be a dictionary or dictionary-like, got string instead.` when calling a library keyword that internally calls `json.loads()` on a dictionary argument. Python direct call works fine; Robot Framework call fails.

**Root cause:** Robot Framework passes `DotDict` instances (a dict subclass) as keyword arguments. Libraries that do `type(x) != type({})` to check if something is a dict will incorrectly branch on `DotDict` because `DotDict != dict`. The `json.loads(string)` call then fails because `json.loads` requires `str`, `bytes`, or `bytearray` — not `DotDict`.

**Diagnostic test (Python direct, works):**
```python
import MaCliApiTest
m = MaCliApiTest.MaCliApiTest()
ret = m.MaCliCallTest(server, funcid, fixpram, json.dumps(unfixpram), 'B', 'B')
# → {'msgcode': -243003, 'msgtext': '功能入参[客户号]不能为空'}  # Works correctly
```

**Diagnostic test (Robot via dynamic API, fails):** Same arguments fail when passed through `Run Keyword`.

**Fix in Robot resource files:** When a library does `json.loads(dict_var)` internally, serialize the dict to JSON string before passing:
```robot
${unfixpram_json}=    Evaluate    json.dumps(dict(${unfixpram}))    modules=json
${ret}=    Ma Cli Call Test    ${server}    ${func_id}    ${fixpram}    ${unfixpram_json}    B    B
```

**Why `dict(${unfixpram})`:** Forces conversion from `DotDict` to plain `dict` before `json.dumps`, ensuring a valid JSON-serializable plain dict.

## CR/LF Line Endings Break Robot Tokenizer

**Symptom:** `[Documentation]` tokenized as `KEYWORD` despite correct spacing. Token inspection shows the entire line including documentation text is one `KEYWORD` token.

**Root cause:** Windows CRLF (`\r\n`) line endings confuse Robot Framework's lexer in some versions. The lexer splits on `\n` but `\r` remains attached to tokens.

**Fix:** Convert all `.robot` files from CRLF to LF before parsing:
```python
import os
for fname in os.listdir(target_dir):
    if fname.endswith('.robot'):
        path = os.path.join(target_dir, fname)
        with open(path, 'rb') as f:
            content = f.read()
        content = content.replace(b'\r\n', b'\n')
        with open(path, 'wb') as f:
            f.write(content)
```

## Common Rationalizations (updated)

| Excuse | Reality |
|--------|---------|
| "It works in Python so it works in Robot" | Dynamic API and direct Python calls have different argument-passing semantics. Always test via `robot --output NONE --report NONE --log NONE` first. |
| "JSON serialization works in Python" | RF uses DotDict (not plain dict). Libraries that do `json.loads(dict_var)` fail on DotDict — needs `json.dumps(dict(dict_var))` first. |
