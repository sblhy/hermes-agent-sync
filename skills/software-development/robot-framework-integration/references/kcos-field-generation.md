# KCOS/SES Field Definitions — Data Sources & Generation

## Source XML Files

| File | Interfaces | Path |
|------|-----------|------|
| KS4_SES_策略业务接口.xml | 44 (12xxxx) | `E:\金证上海总部\malbmtest\MaCliApiTest\` |
| KCOS_27接口提取.xml | 7 (1038xxxx) | `E:\金证上海总部\malbmtest\MaCliApiTest\` |

**Total: 71 interfaces**

## XML Structure (ElementTree)

```xml
<root>
  <lbm funcid="12000001" name="策略委托">
    <in name="资金账户_cash_acct" fix="10025" required="√" type="VARCHAR(20)"/>
    <out name="策略编号_strategy_no" fix="60001"/>
  </lbm>
</root>
```

- Field name format: `中文_en` (split on first `_` to get cn_name, en_name)
- `<in>` = input field; `<out>` = output field
- `required="√"` or `required="X"` means required; empty means optional

## field_definitions.robot Keyword Format

```
Get Interface N
    ${field_map}=    Create Dictionary
    ${cn_map}=    Create Dictionary
    ${type_map}=    Create Dictionary
    ${in_list}=    Create List
    ${req_list}=    Create List
    # 中文名 [in]
    Set To Dictionary    ${field_map}    en_name    FIXID
    Set To Dictionary    ${cn_map}    en_name    中文名
    # ... (all in fields first, sorted by FIX ascending)
    # ... (out-only fields second, sorted by FIX ascending)
    Set To Dictionary    ${type_map}    FIXID    TYPE
    Append To List    ${in_list}    en_name
    Append To List    ${req_list}    en_name    # if required
    RETURN    ${field_map}    ${cn_map}    ${type_map}    ${in_list}    ${req_list}
```

## Field Ordering Rule (2026-05-26 confirmed)

1. **in fields first** (sorted by FIX ID ascending)
2. **out-only fields second** (sorted by FIX ID ascending)
3. out-only = fields that appear in `<out>` but NOT in `<in>` (compared by en_name)

## Generation Script (Python)

```python
import xml.etree.ElementTree as ET

tree = ET.parse(xml_path)
root = tree.getroot()

interfaces = {}
for lbm in root.findall('lbm'):
    func_id = lbm.get('funcid')
    in_fields, out_fields = [], []
    for f in lbm.findall('in'):
        name = f.get('name', '')
        if name:
            cn, en = name.split('_', 1)
            in_fields.append({'cn': cn, 'en': en, 'fix': f.get('fix'),
                              'type': f.get('type', ''),
                              'required': f.get('required', '') in ('√', 'X')})
    for f in lbm.findall('out'):
        name = f.get('name', '')
        if name:
            cn, en = name.split('_', 1)
            out_fields.append({'cn': cn, 'en': en, 'fix': f.get('fix'),
                               'type': f.get('type', '')})
    # out-only = not in in_fields
    in_en = {x['en'] for x in in_fields}
    out_only = [x for x in out_fields if x['en'] not in in_en]
    # sort both by fix_id int
    in_fields.sort(key=lambda x: int(x['fix']) if x['fix'].isdigit() else 0)
    out_only.sort(key=lambda x: int(x['fix']) if x['fix'].isdigit() else 0)
    interfaces[func_id] = {'in': in_fields, 'out_only': out_only}
```

## old_to_new_mapping.robot Format

Key = **老字段FIX ID** (string), Value = **新字段FIX ID** (string):

```robot
Get Old To New Mapping 10388301_12001001
    ${old_to_new}=    Create Dictionary
    # 资产账户_CUACCT_CODE [8920→10025]  # 注释: 老字段_老名 → 新字段_新名
    Set To Dictionary    ${old_to_new}    8920    10025
    RETURN    ${old_to_new}
```

Source: `【中金财富】新策略平台接口转换_20260525.xlsx` (sheet per interface pair).
