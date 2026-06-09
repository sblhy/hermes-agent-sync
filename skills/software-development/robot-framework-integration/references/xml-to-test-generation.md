# XML-Driven RF Test Case Generation

## Overview

Generate/update Robot Framework test case files from interface definition XML (KCOS/KS4_SES field schema XML). Used when the XML spec is updated and all test files must be regenerated.

## Workflow

### Phase 1 — Compare Old vs New XML

```python
import xml.etree.ElementTree as ET

def parse_xml(path):
    tree = ET.parse(path)
    root = tree.getroot()
    ifaces = {}
    for lbm in root.findall("lbm"):
        fid = lbm.get("funcid")
        in_f = {}
        for f in lbm.findall("in"):
            fix = f.get("fix")
            in_f[fix] = {
                "name": f.get("name",""),
                "type": f.get("type",""),
                "req": f.get("required","")
            }
        ifaces[fid] = {"name": lbm.get("name"), "in": in_f}
    return ifaces

old = parse_xml("old.xml")
new = parse_xml("new.xml")

old_set, new_set = set(old.keys()), set(new.keys())
added = new_set - old_set
removed = old_set - new_set
common = old_set & new_set

for fid in sorted(common):
    o, n = old[fid], new[fid]
    o_in, n_in = o["in"], n["in"]
    changes = []
    for fix in sorted(n_in.keys() - o_in.keys()):
        changes.append(f"+ {fix} {n_in[fix]['name']} type={n_in[fix]['type']} req={n_in[fix]['req']}")
    for fix in sorted(o_in.keys() - n_in.keys()):
        changes.append(f"- {fix} {o_in[fix]['name']} (was: type={o_in[fix]['type']})")
    for fix in sorted(n_in.keys() & o_in.keys()):
        if n_in[fix]["type"] != o_in[fix]["type"]:
            changes.append(f"~ {fix} TYPE: {o_in[fix]['type']} -> {n_in[fix]['type']}")
        if n_in[fix]["req"] != o_in[fix]["req"]:
            changes.append(f"~ {fix} REQ: '{o_in[fix]['req']}' -> '{n_in[fix]['req']}'")
```

### Phase 2 — English Name Extraction

XML name format: `中文名_english_name` where english_name may contain underscores.

```python
def make_en(raw_name):
    """Extract English name. Split on first underscore only!"""
    if "_" in raw_name:
        return raw_name.split("_", 1)[1]
    return raw_name

def make_cn(raw_name):
    """Extract Chinese name (before first underscore)."""
    if "_" in raw_name:
        return raw_name.split("_", 1)[0]
    return raw_name
```

**Common mistakes:**
- `raw_name.split("_")[-1]` breaks on names like `cli_reference_1` → produces `1` instead of `cli_reference_1`
- `raw_name.split("_", 1)[1]` correctly gives `cli_reference_1`

### Phase 3 — Generate field_definitions.robot Entry

Each `Get Interface N` keyword returns 5 lists: `${field_map} ${cn_map} ${type_map} ${in_list} ${req_list}`

```python
def generate_interface_keyword(fid, data):
    lines = [f"Get Interface {fid}"]
    lines.append("\t${field_map}=    Create Dictionary")
    lines.append("\t${cn_map}=    Create Dictionary")
    lines.append("\t${type_map}=    Create Dictionary")
    lines.append("\t${in_list}=    Create List")
    lines.append("\t${req_list}=    Create List")

    for f in data["in"]:
        lines.append(f"\t# {f['cn']} [in]")
        lines.append(f"\tSet To Dictionary    ${{field_map}}    {f['en']}    {f['fix']}")
        lines.append(f"\tSet To Dictionary    ${{cn_map}}    {f['en']}    {f['cn']}")
        lines.append(f"\tSet To Dictionary    ${{type_map}}    {f['fix']}    {f['type']}")
        lines.append(f"\tAppend To List    ${{in_list}}    {f['en']}")
        if f['req'] in ('√', 'yes', 'true'):
            lines.append(f"\tAppend To List    ${{req_list}}    {f['en']}")

    for f in data["out"]:
        lines.append(f"\t# {f['cn']} [out]")
        lines.append(f"\tSet To Dictionary    ${{field_map}}    {f['en']}    {f['fix']}")
        lines.append(f"\tSet To Dictionary    ${{cn_map}}    {f['en']}    {f['cn']}")

    lines.append("\tRETURN    ${field_map}    ${cn_map}    ${type_map}    ${in_list}    ${req_list}")
    return "\n".join(lines)
```

### Phase 4 — Generate Test Case Files

For each interface, generate:
- 1 `ALL_必填字段缺失` test (calls `全部字段缺失`)
- 1 `{fix}_{en}_{cn}_缺失_必填` per REQUIRED field (calls `必填字段缺失`)
- 1 `{fix}_{en}_{cn}_不传_非必填` + 1 `{fix}_{en}_{cn}_传空值_非必填` per OPTIONAL field

```python
def generate_test_file(fid, data):
    lines = []
    lines.append("*** Settings ***")
    lines.append("Library    Collections")
    lines.append("Library    MaCliApiTest")
    lines.append("Resource    common.robot")
    lines.append("")
    lines.append("*** Test Cases ***")
    lines.append("")
    lines.append(f"{fid}_ALL_必填字段缺失")
    lines.append(f"\t[Documentation]    全部字段缺失 -> -243003")
    lines.append(f"\t全部字段缺失    {fid}")
    lines.append("")

    for f in data["in"]:
        if f['req'] in ('√', 'yes', 'true'):
            lines.append(f"{fid}_{f['fix']}_{f['en']}_{f['cn']}_缺失_必填")
            lines.append(f"\t[Documentation]    【必填】{f['cn']} 缺失 -> -243003")
            lines.append(f"\t必填字段缺失    {fid}    {f['en']}")
            lines.append("")

    for f in data["in"]:
        if f['req'] not in ('√', 'yes', 'true'):
            lines.append(f"{fid}_{f['fix']}_{f['en']}_{f['cn']}_不传_非必填")
            lines.append(f"\t[Documentation]    【非必填】{f['cn']} 不传")
            lines.append(f"\t非必填字段不传    {fid}    {f['en']}")
            lines.append("")
            lines.append(f"{fid}_{f['fix']}_{f['en']}_{f['cn']}_传空值_非必填")
            lines.append(f"\t[Documentation]    【非必填】{f['cn']} 传空值")
            lines.append(f"\t非必填字段传空值    {fid}    {f['en']}")
            lines.append("")

    return "\n".join(lines)
```

### Phase 5 — Generate Business Test Files

Business test files need the exact keyword name from `business_keywords.robot`, not from the XML interface name.

```python
# KW_MAP: exact keyword names from business_keywords.robot
KW_MAP = {
    "12000001": "接口_12000001_策略委托",
    "12000003": "接口_12000003_策略撤销",
    # ... all FID → keyword_name pairs
}
```

Business test file structure:
```
*** Settings ***
Library           Collections
Library           MaCliApiTest
Resource          ../common.robot
Resource          ../business_keywords.robot

*** Variables ***
${REAL_CUST_ID}    1010010088
${REAL_CASH_ACCT}    1010010088
${REAL_CASH_ACCT_TYPE}    0
# ... other real data variables

*** Test Cases ***
{name}_正常提交
    ${biz}=    Get All Base Params    {fid}
    # Set real business values for required fields
    Set To Dictionary    ${biz}    {fix}    {value}
    ${ret}=    {keyword}    ${biz}
    ${msgcode}=    Get From Dictionary    ${ret}    msgcode
    Should Be Equal As Integers    ${msgcode}    0
```

### Phase 6 — Dryrun Verification

Must use **Windows Python** (not WSL Python) because MaCliApiTest is a Windows-only DLL.

```python
import subprocess, sys

test_dir = r"E:\....\robot_tests_win"

r = subprocess.run(
    [sys.executable, '-m', 'robot', '--dryrun',
     '--log', 'NONE', '--report', 'NONE', '--output', 'NONE',
     '--consolecolors', 'off',
     '12000034_外部普通单成交推送.robot'],
    capture_output=True, text=True, cwd=test_dir, timeout=30
)
```

**Key points:**
- Use `sys.executable` (Windows Python: `C:\Python311\python.exe`)
- Set `cwd=test_dir` so resource paths (`common.robot`, `field_definitions.robot`) resolve correctly
- Output is in stdout, not stderr
- Parse last line containing "tests, ... passed, ... failed" for summary

## Pitfalls

### 1. Keyword name mismatch in business tests
The keyword name in business_keywords.robot may differ from the XML interface name. Example:
- XML: `12000019 策略人工干预接口`
- business_keywords.robot: `接口_12000019_策略人工干预` (no "接口" at end)
- **Always verify against business_keywords.robot, not XML**

### 2. Empty interfaces (IN:0, OUT:0)
Interfaces like 12009003-12009006 have no in/out fields. They only need:
- 1 `ALL_必填字段缺失` test
- No required/optional field tests

### 3. File encoding
RF files need `\r\n` (Windows line endings), not just `\n`.

### 4. Regex for extracting Get Interface blocks
```python
# CORRECT: find keyword end
idx = content.find("Get Interface " + fid)
next_idx = content.find("\nGet Interface ", idx + 1)
if next_idx < 0: next_idx = len(content)
block = content[idx:next_idx]

# NOT: re.search(r"Get Interface " + fid + r"\n.*?(?=\nGet Interface \d{8}|\Z)", ...)
# because group(0) is the full match, NOT group(1)
```

### 5. in_list contains English names, not FIX IDs
`Append To List ${in_list} cash_acct` — the list contains field names, not FIX IDs.
But `Set To Dictionary ${type_map} 10025 VARCHAR(20)` — type_map keys ARE FIX IDs.

### 6. Required field detection
- XML `required="√"` → REQUIRED
- XML `required="X"` → OPTIONAL (not in req_list)
- XML `required=""` (empty) → OPTIONAL (same as X)
- Check: `req in ('√', 'yes', 'true')`
