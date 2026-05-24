# RF Keyword Call Syntax & File-Writing Patterns (May 2026)

## Calling Parameterized Keywords with Spaces in Name

**Problem**: `Run Keyword Get Params ${func_id}    ${params}` fails with `No keyword with name 'Get Params' found`.

**Root cause**: RF parses `Run Keyword Get` as the keyword call, leaving `Params ${func_id}` as its arguments. RF then looks for a keyword named `Get` (not `Get Params`).

**Correct syntax** — explicit separator spaces:
```robot
Run Keyword    Get Params ${func_id}    ${params}
#        ↑↑↑↑↑  4 spaces between "Keyword" and keyword name
```

The keyword name is `Get Params ${func_id}` (with variable expanded), passed as the first argument to `Run Keyword`. `${params}` is the second argument.

**Rule**: When calling a keyword whose name contains spaces, always use `Run Keyword    keyword_name    arg1    arg2` with 4 spaces between `Run Keyword` and the keyword name.

## Python String Literals for RF Variable Output

**Problem**: `f'Set Variable    \${func_id}'` writes literal `\$` to file; `'\${func_id}'` writes literal `${func_id}`.

- `f'...${var}...'` → Python interpolates `var` → RF sees value
- `'...\${var}...'` → literal `\$` in file (RF can't resolve)
- `'...${var}...'` → literal `${var}` in file → RF resolves correctly

**For writing RF keyword definitions with `${func_id}` as a literal RF variable token**:
```python
line = f'    Run Keyword    Get Params ${{func_id}}    ${{params}}'
# WRONG: f-string with $ embedded → Python tries to interpolate ${func_id}
#        (and fails if {func_id} not defined in Python)

# CORRECT — two approaches:
line = '    Run Keyword    Get Params ${func_id}    ${params}'
# OR:
line = f'    Run Keyword    Get Params $' + '{func_id}    ${params}'
```

**Key rule**: When the output file must contain a literal `${VARIABLE}` that RF will resolve, use plain single-quoted strings (`'...'`) without any backslash escaping. Do NOT use f-strings unless you want Python to interpolate the variable.

## Newline Handling — LF vs CRLF

**Problem**: `content = line1 + '\\n' + line2` produces literal `\` + `n` characters, not line breaks.

**Correct approach — list + join**:
```python
lines = []
lines.append('*** Keywords ***')
lines.append('Keyword Name')
lines.append('    Log    hello')
content = '\n'.join(lines) + '\n'  # correct LF-only newlines
```

**WRONG**:
```python
content = line1 + '\\n' + line2  # literal backslash-n in file
```

**Verification** (count LF vs CRLF):
```python
with open(path, 'rb') as f:
    data = f.read()
lf_count = data.count(b'\n')
crlf_count = data.count(b'\r\n')
print(f'LF={lf_count}, CRLF={crlf_count}')
# For Robot files: LF > 0, CRLF = 0
```

## json.loads in Variables Evaluate

**Confirmed working pattern** (May 21, 2026):
```robot
*** Variables ***
${FIELD_NAMES}    {"12000001": {"cl_strategy_no": "客户端策略编号"}, ...}

获取字段中文名
    [Arguments]    ${func_id}    ${field_name}
    ${result}=    Evaluate    json.loads($FIELD_NAMES).get(str($func_id), {}).get(str($field_name), "")
    [Return]    ${result}
```

**Why json.loads is needed**: RF serializes Evaluate results in Variables section to JSON strings. Without json.loads, the Evaluate receives the string `"{\"12000001\": {...}}"` not the dict.

## param= Value with Equals Sign

**Problem**: `Set To Dictionary    ${params}    60163    param=60163` → RF parses `=` as token separator.

**Fix**: Escape the equals sign with backslash:
```robot
Set To Dictionary    ${params}    60163    param\=60163
```

## execute_code write_file Truncation

**Confirmed bug**: `execute_code`'s `write_file()` silently truncates at ~5000 bytes.

**Always use**:
```python
script = r'''
content = open(r"path\\to\\file.robot", "r", encoding="utf-8").read()
# ... generate new content ...
with open(r"path\\to\\file.robot", "w", encoding="utf-8", newline="\n") as f:
    f.write(new_content)
print(f"Written {len(new_content)} chars")
'''
with open(r"C:\Users\li527\AppData\Local\Temp\_gen.py", "w", encoding="utf-8") as f:
    f.write(script)
subprocess.run(["python", r"C:\Users\li527\AppData\Local\Temp\_gen.py"], check=True)
```

**Always verify**:
```python
with open(r"path\to\file.robot", "rb") as f:
    actual = len(f.read())
assert actual == len(new_content), f"Truncated: expected {len(new_content)}, got {actual}"
```
