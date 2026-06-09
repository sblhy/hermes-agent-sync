# XML-Driven RF Test Generation

## Overview
Generate/update Robot Framework `field_definitions.robot` interface keywords and test case files from KS4_SES/KCOS XML interface specification files.

## English Name Extraction from XML `name` Attribute

XML name format: `中文名_english_name`

```python
# CORRECT: split on first underscore only
en_name = raw_name.split("_", 1)[1]  # "预留信息1_cli_reference_1" → "cli_reference_1"
cn_name = raw_name.split("_", 1)[0]  # "预留信息1_cli_reference_1" → "预留信息1"

# WRONG: split on last underscore
en_name = raw_name.split("_")[-1]    # "预留信息1_cli_reference_1" → "1" (WRONG!)
```

**Pitfall:** English names often contain underscores (`cli_reference_1`, `cash_acct_type`, `stra_order_sn`). Using `split("_")[-1]` truncates them. Always split on the first underscore and take the remainder.

## Interface Definition Generation

```python
def generate_interface_keyword(fid, data):
    lines = []
    lines.append(f"Get Interface {fid}")
    lines.append("\t${field_map}=    Create Dictionary")
    lines.append("\t${cn_map}=    Create Dictionary")
    lines.append("\t${type_map}=    Create Dictionary")
    lines.append("\t${in_list}=    Create List")
    lines.append("\t${req_list}=    Create List")
    
    for f in data["in"]:
        lines.append(f"\tSet To Dictionary    ${{field_map}}    {f['en']}    {f['fix']}")
        lines.append(f"\tSet To Dictionary    ${{cn_map}}    {f['en']}    {f['cn']}")
        lines.append(f"\tSet To Dictionary    ${{type_map}}    {f['fix']}    {f['type']}")
        lines.append(f"\tAppend To List    ${{in_list}}    {f['en']}")
        if f['req'] in ('√', 'yes', 'true'):
            lines.append(f"\tAppend To List    ${{req_list}}    {f['en']}")
    
    for f in data["out"]:
        lines.append(f"\tSet To Dictionary    ${{field_map}}    {f['en']}    {f['fix']}")
        lines.append(f"\tSet To Dictionary    ${{cn_map}}    {f['en']}    {f['cn']}")
    
    lines.append("\tRETURN    ${field_map}    ${cn_map}    ${type_map}    ${in_list}    ${req_list}")
    return "\n".join(lines)
```

## Test Case File Generation

### Interface Test Files (接口测试)

```python
def generate_test_file(fid, data):
    lines = []
    lines.append("*** Settings ***")
    lines.append("Library    Collections")
    lines.append("Library    MaCliApiTest")
    lines.append("Resource    common.robot")
    lines.append("")
    lines.append("*** Test Cases ***")
    lines.append(f"{fid}_ALL_必填字段缺失")
    lines.append(f"\t[Documentation]    全部字段缺失 -> -243003")
    lines.append(f"\t全部字段缺失    {fid}")
    
    # Required field tests
    for f in data["in"]:
        if f['req'] in ('√', 'yes', 'true'):
            lines.append(f"{fid}_{f['fix']}_{f['en']}_{f['cn']}_缺失_必填")
            lines.append(f"\t[Documentation]    【必填】{f['cn']} 缺失 -> -243003")
            lines.append(f"\t必填字段缺失    {fid}    {f['en']}")
    
    # Optional field tests
    for f in data["in"]:
        if f['req'] not in ('√', 'yes', 'true'):
            lines.append(f"{fid}_{f['fix']}_{f['en']}_{f['cn']}_不传_非必填")
            lines.append(f"\t非必填字段不传    {fid}    {f['en']}")
            lines.append(f"{fid}_{f['fix']}_{f['en']}_{f['cn']}_传空值_非必填")
            lines.append(f"\t非必填字段传空值    {fid}    {f['en']}")
    
    return "\n".join(lines)
```

**Naming convention:** `{fid}_{fix}_{en}_{cn}_{测试类型}.robot`

### Business Test Files (业务测试)

```python
# Must use exact KW_MAP names from business_keywords.robot
KW_MAP = {
    "12000001": "接口_12000001_策略委托",
    "12000019": "接口_12000019_策略人工干预",  # Note: no "接口" suffix
    ...
}
```

**Critical:** The keyword name in business_keywords.robot may differ from the XML interface name. Always check business_keywords.robot for the exact name.

**Business test file naming:** `{short_name}_业务测试.robot` (same short_name used in KW_MAP)

## Old vs New XML Comparison

Only compare interfaces present in BOTH XMLs. Focus on:
1. **Added fields** (+): new fields not in old XML
2. **Removed fields** (-): fields deleted from old XML
3. **Type changes** (~): e.g., CPRICE → CPRICE4
4. **Required changes** (~): e.g., req='X' → req='√'

**Typical result:** Most interfaces are identical between versions. Expect only 1-2 interfaces with real changes and a handful of new interfaces.

```python
old_set = set(old.keys())
new_set = set(new.keys())
added = new_set - old_set
removed = old_set - new_set
common = old_set & new_set

for fix in sorted(common):
    # Compare field-by-field
    if n["type"] != o["type"]:  # type change
    if n["req"] != o["req"]:    # required change
```

## Dryrun Validation

Must use **Windows Python** (not WSL bash) to run robot --dryrun because MaCliApiTest DLL is only on Windows.

```python
import subprocess, sys

test_dir = r"E:\...\robot_tests_win"
r = subprocess.run(
    [sys.executable, '-m', 'robot', '--dryrun', '--log', 'NONE', '--report', 'NONE', '--output', 'NONE', '--consolecolors', 'off'] + test_files,
    capture_output=True, text=True, cwd=test_dir, timeout=120
)
# Parse: look for "X tests, Y passed" line
```

**Do NOT use WSL terminal's `robot` command** — it will fail with `No keyword with name 'Ma Cli Call Test' found`.

## RF File Formatting

- **Line endings:** Windows CRLF (`\r\n`) — use `newline="\r\n"` in file writes
- **Tabs:** Use `\t` for keyword body indentation (1 tab = RIDE visual 4 spaces)
- **Cell spacing:** 4 spaces between keyword name and arguments

## Business Test Execution: Placeholder Limitations

`Get All Base Params` generates **placeholder values** (e.g., `TEST_60004`, `TEST`, `1`, `0`, `100.0`) that satisfy field type/length but NOT server business validation.

**Passes:** Missing-required-field tests (server returns -243003 correctly)
**Fails:** Normal-submit tests (server rejects placeholder values — e.g., "交易板块错误,交易板块:[TEST]")

For normal-submit tests to pass, ALL interface fields must be overridden with real business data:
```robot
${biz}=    Get All Base Params    12000001
Set To Dictionary    ${biz}    60004    ${REAL_CUST_ID}     # Override with real data
Set To Dictionary    ${biz}    10025    ${REAL_CASH_ACCT}
...
```

## File System Paths (WSL2 Context)

Windows paths on WSL2 mount under `/mnt/`:
- `E:\...` → `/mnt/e/...`
- `C:\Users\...` → `/mnt/c/Users/...`

The `read_file` tool cannot access `/mnt/e/` — use `terminal("cat '/mnt/e/path'")` or copy via terminal then read from `/tmp/`.

`execute_code` runs Windows Python (C:\Python311) which can access `E:\...` paths directly. Terminal runs WSL bash which uses `/mnt/e/...`.
