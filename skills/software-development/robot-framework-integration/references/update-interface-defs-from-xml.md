# Update RF Interface Definitions from XML

A repeatable workflow for when an updated `KS4_SES_策略业务接口_YYYYMMDD.xml` arrives and you need to update `field_definitions.robot` (the `Get Interface N` keywords) and all downstream test case files.

## Access Pattern: WSL2 + Windows Cross-Filesystem

The terminal tool runs via WSL2 bash; `read_file` and `execute_code` run from Windows Python. Only terminal can access `/mnt/e/...` paths.

```bash
# Copy XML to /tmp/ so both environments can reach it
cp '/mnt/e/金证上海总部/中金财富新策略执行平台/KS4_SES_策略业务接口_YYYYMMDD.xml' /tmp/ks4_ses.xml
```

For execute_code scripts: write to `/tmp/` via terminal, use base64 encoding to avoid bash quoting issues:

```python
import base64
from hermes_tools import terminal

script = r'''...python code...'''
encoded = base64.b64encode(script.encode()).decode()
result = terminal('echo ' + encoded + ' | base64 -d > /tmp/script.py && python3 /tmp/script.py', workdir="/tmp", timeout=60)
```

**Terminal workdir fix:** If the terminal session has a stale/hanging workdir, override with `workdir="/tmp"`.

## Step 1: Parse New XML and Extract Interface Data

```python
import xml.etree.ElementTree as ET

tree = ET.parse("/tmp/ks4_ses.xml")
root = tree.getroot()
new_if = {}
for lbm in root.findall("lbm"):
    fid = lbm.get("funcid")
    in_f = {}
    for f in lbm.findall("in"):
        raw_name = f.get("name", "")   # format: "中文名_english_name"
        en_name = raw_name.split("_", 1)[1] if "_" in raw_name else raw_name
        fix = f.get("fix")
        in_f[fix] = {"en": en_name, "type": f.get("type"), "req": f.get("required", "")}
    new_if[fid] = {"name": lbm.get("name"), "in": in_f}
```

**XML name attribute format:** `实体编码_entity_code` — Chinese before first `_`, English after. Always use `split("_", 1)[1]` (NOT `split("_")[-1]`) because English names can contain underscores (e.g. `cli_reference_1`, `strategy_group_no`).

## Step 2: Extract Existing Field Data from field_definitions.robot

field_definitions.robot stores each interface in a `Get Interface NNNNNNNN` keyword block. Data is stored as RF dictionary/list operations:

```robot
Set To Dictionary    ${field_map}    entity_code    20055      # en_name → fix
Set To Dictionary    ${cn_map}     entity_code    实体编码      # en_name → cn_name
Set To Dictionary    ${type_map}    20055    VARCHAR(32)       # fix → type
Append To List    ${in_list}    entity_code                   # en_name in order
Append To List    ${req_list}    entity_code                  # en_name (required-only)
```

**Extract via regex in Python (run via terminal):**

```python
import re

with open("/mnt/e/.../field_definitions.robot", "r", encoding="utf-8") as f:
    content = f.read()

# Find a specific interface block
idx = content.find("Get Interface " + funcid + "\n")
next_idx = content.find("\nGet Interface ", idx + 1)
if next_idx < 0: next_idx = len(content)
block = content[idx:next_idx]

# Extract fix→type mapping
old_types = dict(re.findall(r'Set To Dictionary\s+\${type_map}\s+(\d+)\s+(\S+)', block))

# Extract en_name→fix mapping (reverse of field_map)
old_fix_to_en = dict(re.findall(r'Set To Dictionary\s+\${field_map}\s+(\S+)\s+(\d+)', block))
old_en_to_fix = {v: k for k, v in old_fix_to_en.items()}

# Extract required fields
old_req = set()
for line in block.split("\n"):
    if "Append To List" in line and "${req_list}" in line:
        parts = line.strip().split()
        if len(parts) >= 5:   # Append To List ${req_list} field_name → parts[0..4]
            en = parts[4]
            if en in old_en_to_fix:
                old_req.add(old_en_to_fix[en])
```

**Pitfall:** `line.split()` on RF lines yields: `['Append', 'To', 'List', '${req_list}', 'field_name']` — the field name is at index **4**, not 3 (because `Append To List` is 3 words, then `${req_list}` at index 3, then the field name at index 4).

## Step 3: Three-Way Field Comparison

Compare by **FIX ID** (not English name), since FIX IDs are the stable key across interface versions:

```python
new_fixes = set(new_if[funcid]["in"].keys())
old_fixes = set(old_types.keys())

added = new_fixes - old_fixes          # Fields in XML but missing from RF
removed = old_fixes - new_fixes        # Fields in RF but not in XML
common = new_fixes & old_fixes         # Fields in both

# Check type changes
for fix in sorted(common):
    new_t = new_if[fid]["in"][fix]["type"]
    old_t = old_types.get(fix, "")
    if new_t and old_t and new_t != old_t:
        print(f"  ~ {fix}: {old_t} -> {new_t}")

# Check required changes
for fix in sorted(common):
    new_req = new_if[fid]["in"][fix]["req"] in ("√", "yes", "true")
    old_req = fix in old_req_set
    if new_req != old_req:
        label = "NOW_REQ" if new_req else "NOW_OPT"
        print(f"  ~ {fix}: {label}")
```

**Common false positives to watch for:**
- `req=""` (empty) vs `req="X"` — both mean NOT required, but Python treats empty string as falsy
- RF field_map has en_name→fix; always use the reverse lookup correctly
- RF type_map uses fix→type; check the dict key is a string not integer

## Step 4: Applicable Change Categories

| Change Type | Action Needed |
|-------------|--------------|
| **New field added** | Add to field_map, cn_map, type_map, in_list; add to req_list if required |
| **Field removed** | Remove from field_map, cn_map, type_map, in_list, req_list |
| **Type changed** | Update type_map entry |
| **Required changed** | Add/remove from req_list |
| **New interface** | Generate full `Get Interface N` keyword; create test case file |
| **Only required changed** | May also need to update test case assertions |

## Step 5: Regenerating field_definitions.robot

For the 10 new 12xxxxx interfaces typically found in updates:

Parse the XML `<in>` and `<out>` elements per interface, generate RF keyword blocks:

```
Get Interface NNNNNNNN
    ${field_map}=    Create Dictionary
    ${cn_map}=    Create Dictionary
    ${type_map}=    Create Dictionary
    ${in_list}=    Create List
    ${req_list}=    Create List
    # 中文名 [in]
    Set To Dictionary    ${field_map}    en_name    fix_id
    Set To Dictionary    ${cn_map}    en_name    中文名
    Set To Dictionary    ${type_map}    fix_id    TYPE
    Append To List    ${in_list}    en_name
    ...Append To List    ${req_list}    en_name  (if required)...
    # OUT fields go to field_map/cn_map only (no in_list/req_list/type_map)
    Set To Dictionary    ${field_map}    out_en_name    out_fix
    Set To Dictionary    ${cn_map}    out_en_name    中文名
    RETURN    ${field_map}    ${cn_map}    ${type_map}    ${in_list}    ${req_list}
```

## Common Pitfalls

1. **XML name attribute has `中文名_英文名` format** — always extract English name with `split("_", 1)[1]`
2. **stale terminal workdir** — always pass `workdir="/tmp"` explicitly
3. **base64 encoding for multiline scripts** — avoids bash quoting hell with multiline Python containing ${} and ""
4. **`m.group(0)` vs `m.group(1)`** — non-capturing lookahead regexes only have group 0
5. **Field addition vs name change** — if fields show ADD+REM for the same fix, it's a naming convention mismatch, not a real change
6. **Interfaces with 0 IN fields** — `12009003`/`12009004`/`12009005`/`12009006` have no in/out fields — generate empty Get Interface keywords
