# KCOS Interface Test Generation Workflow (May 22, 2026)

## Source Files

| File | Purpose |
|------|---------|
| KCOS_27接口提取.xml | 27 interfaces with field definitions (en_name, fix_id) |
| KCOS事务功能标准接口文档.xml | Required attributes (with required="√"/"X") |
| KCOS内部功能标准接口文档.xml | Required attributes |
| KCOS柜面功能标准接口文档.xml | Required attributes |
| KCOS查询功能标准接口文档.xml | Required attributes |
| 极速交易系统-融资融券接口接口文档.xml | Required attributes |
| 极速交易系统-交易查询接口接口文档.xml | (no required attr yet) |
| 极速交易系统-对接辅助接口接口文档.xml | (no required attr yet) |
| 极速交易系统-参数管理接口接口文档.xml | (no required attr yet) |

## Required Attribute Format

```xml
<in name="资产账户_CUACCT_CODE" fix="8920" required="√" value=""/>
```
- `required="√"` = 必填 (required)
- `required="X"` or `required="x"` = 非必填 (optional)

## Test Case Naming Convention

```
{FUNC_ID}_{FIX_ID}_{en_name}_{scenario}
```

Scenarios:
- `缺失_必填` — required field removed → expect -243003
- `不传_非必填` — optional field removed → expect ≠ 2101, ≠ -243003
- `传空值_非必填` — optional field set to empty → expect ≠ 2101, ≠ -243003
- `ALL_必填字段缺失` — all fields unfixpram empty → expect -243003

## Generation Steps

1. Parse KCOS_27接口提取.xml for all interfaces and their in/out fields
2. Parse all XML files with required attributes to build (func_id, en_name) → required_map
3. For each interface:
   a. Generate test .robot file with ALL + per-field tests
   b. Add Get Params N keyword to common.robot (field_map: en_name → fix_id)
   c. Classify fields as required (√) or optional (X) based on required_map
   d. Default: all required if no data available
4. Run dryrun to verify syntax

## Example Output (10388101 策略委托)

- 9 required fields → 9 必填字段缺失 tests
- 55 optional fields → 110 tests (55 不传 + 55 传空值)
- 1 ALL test
- Total: 120 tests

## Coverage Status (May 22, 2026)

| Status | Count | Interfaces |
|--------|-------|-----------|
| With required data | 19 | 10301105, 10302010, 10303001, 10303005, 10321xxx, 10322xxx, 10323xxx, 103881xx, 103883xx, 10388710 |
| Missing required data | 8 | 10301034, 10302001, 10303002, 10303131, 10305015, 10305019, 10305107, 10309005 |
