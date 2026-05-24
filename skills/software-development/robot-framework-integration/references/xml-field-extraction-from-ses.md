# XML Field Extraction from KS4_SES_策略业务接口.xml

## Source File
`E:\金证上海总部\malbmtest\MaCliApiTest\KS4_SES_策略业务接口.xml`

## XML Structure
```xml
<lbm funcid="12000001" name="策略委托_cl_strategy_no">
    <field name="英文名" fix="FIXID"/>
    ...
</lbm>
```

Each `<lbm>` has `funcid` (8-digit) and `name` (Chinese_English). Each `<field>` has `name` (field label like "英文名", "FIX ID") and `fix` (numeric value).

## Parsing Technique

**Key pitfall**: The `name` attribute contains Chinese characters followed by `_` then English name (e.g., `策略委托_cl_strategy_no`). The Chinese text `策略编码` in UTF-8 contains byte `5F` which equals ASCII `_`. So `rsplit('_', 1)` would split inside the Chinese bytes, not at the English name boundary.

**Correct approach** — use `split('_', 1)` on the FIRST underscore:
```python
name_attr = "策略委托_cl_strategy_no"  # Chinese_utf8_5F + English
parts = name_attr.split('_', 1)  # ['策略委托', 'cl_strategy_no']
en_name = parts[-1]  # 'cl_strategy_no'
```

**Wrong approach**:
```python
en_name = name_attr.rsplit('_', 1)[-1]  # 'strategy_no' — split INSIDE the English name!
```

## Verified Parsing Script
```python
import re

xml_path = r'E:\金证上海总部\malbmtest\MaCliApiTest\KS4_SES_策略业务接口.xml'
with open(xml_path, 'r', encoding='utf-8') as f:
    content = f.read()

func_data = {}
for lbm_m in re.finditer(r'<lbm\s+funcid="(\d+)"[^>]*>(.*?)</lbm>', content, re.DOTALL):
    func_id = lbm_m.group(1)
    lbm_body = lbm_m.group(2)
    en_to_fix = {}
    for field_m in re.finditer(r'<field\s+name="英文名"[^>]*fix="([^"]+)"/>', lbm_body):
        raw_name = lbm_m.group(0).split('name="')[1].split('"')[0]  # e.g. "策略委托_cl_strategy_no"
        en_name = raw_name.split('_', 1)[-1]
        fix_id = field_m.group(1)
        en_to_fix[en_name] = fix_id
    func_data[func_id] = en_to_fix

# Result: {'12000001': {'cl_strategy_no': '60000', 'broker_id': '10022', 'cust_id': '60004', ...}}
print(f"Parsed {len(func_data)} func IDs from XML")
for fid, fields in sorted(func_data.items()):
    print(f"  {fid}: {len(fields)} fields")
```

## Building Get Params N Keywords
```python
for func_id, en_to_fix in func_data.items():
    block = f"Get Params {func_id}\n"
    block += "    [Arguments]    ${params}\n"
    block += "    ${field_map}=    Create Dictionary\n\n"
    for en_name, fix_id in en_to_fix.items():
        block += f"    Set To Dictionary    ${{field_map}}    {en_name}    {fix_id}\n"
    block += "\n"
    # params SETs from original file...
    block += "\n    [Return]    ${field_map}\n"
```

## Current Status (May 21, 2026)
- 44 func IDs extracted from XML
- 4 func IDs not in XML (12009004, 12009005, 12009006, 12009007) — these retain original params SET content
- 937/939 dryrun PASS with this data
