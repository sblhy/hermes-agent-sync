# KCOS/KSMP XML Field Definition Extraction

## Overview
Extract field definitions from KCOS/KSMP XML interface specification files and generate `field_definitions.robot` keyword definitions for Robot Framework.

## XML Format
Files from `D:\MaCliApiTest\` or `E:\金证上海总部\malbmtest\MaCliApiTest\`:

### in field format:
```xml
<in name="资产账户_CUACCT_CODE" fix="8920" required="√" type="VARCHAR(16)" value=""/>
```
Attributes order: `name`, `fix`, `required`, `type`

### out field format:
```xml
<out name="定位串_QRY_POS" fix="8991" type="VARCHAR(32)" value=""/>
```
Attributes order: `name`, `fix`, `type`

## Required Field Detection
- `required="√"` → field is required (必填)
- `required="X"` or missing → field is optional

## Regex Patterns
```python
# in fields - attributes: name fix required type
in_pat = re.compile(
    r'<in\s+name="([^"]+)"\s+fix="([^"]+)"(?:\s+required="([^"]*)")?(?:\s+type="([^"]*)")?',
    re.IGNORECASE
)

# out fields - attributes: name fix type
out_pat = re.compile(
    r'<out\s+name="([^"]+)"\s+fix="([^"]+)"(?:\s+type="([^"]*)")?',
    re.IGNORECASE
)
```

## Key Learning: Attribute Order Matters
**WRONG assumption**: `type` comes before `required`
**CORRECT order**: `name fix required type` (as shown in actual XML)

Initial attempts failed because the regex expected `type` before `required`, but the XML has `required` before `type`.

## Workflow
1. List all .robot test files to find referenced interface IDs (format: `{func_id}_*.robot`)
2. For each XML file, extract lbm blocks using funcid
3. Parse in/out fields with correct attribute order
4. Generate `Get Interface {func_id}` keywords with:
   - field_map (en_name → fix_id)
   - cn_map (en_name → cn_name)
   - type_map (fix_id → type)
   - in_list (ordered list of in field names)
   - req_list (required in field names only)

## Output Format
```
Get Interface {func_id}
    ${field_map}=    Create Dictionary
    ${cn_map}=    Create Dictionary
    ${type_map}=    Create Dictionary
    ${in_list}=    Create List
    ${req_list}=    Create List
    # 中文名 [in]
    Set To Dictionary    ${field_map}    {en_name}    {fix_id}
    Set To Dictionary    ${cn_map}    {en_name}    {cn_name}
    ...
    Set To Dictionary    ${type_map}    {fix_id}    {type}
    Append To List    ${in_list}    {en_name}
    [if required] Append To List    ${req_list}    {en_name}
    RETURN    ${field_map}    ${cn_map}    ${type_map}    ${in_list}    ${req_list}
```

## Common XML Files
- `KCOS查询功能标准接口文档.xml` - 103xxx query interfaces
- `KCOS柜面功能标准接口文档.xml` - 103xxx counter interfaces
- `KCOS内部功能标准接口文档.xml` - 103xxx internal interfaces
- `KCOS事务功能标准接口文档.xml` - 103xxx transaction interfaces
- `KS4_SES_策略业务接口.xml` - 12xxx SES interfaces
- `极速交易系统-*.xml` - Fast trading system interfaces

## Pitfalls
1. **Attribute order**: Always verify actual XML attribute order, don't assume
2. **Missing type**: Default to `VARCHAR(64)` when type attribute is absent
3. **Only include referenced interfaces**: Don't generate all 2000+ interfaces, only those in .robot test files
