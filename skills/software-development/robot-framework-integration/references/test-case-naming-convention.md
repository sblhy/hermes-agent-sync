# Test Case Naming Convention (May 23, 2026)

## Format

```
{func_id}_{fix_id}_{en_name}_{cn_name}_{test_type}
```

## Test Types

| Suffix | Description | Expected msgcode | Keyword |
|--------|-------------|-----------------|---------|
| `缺失_必填` | Required field removed from unfixpram | `== -243003` | 必填字段缺失 |
| `不传_非必填` | Optional field removed from unfixpram | `!= 2101 AND != -243003` | 非必填字段不传 |
| `传空值_非必填` | Optional field set to empty in unfixpram | `!= 2101 AND != -243003` | 非必填字段传空值 |

Plus one per file: `{func_id}_ALL_必填字段缺失` — sends only protocol fields.

## Examples

```
12000001_60000_cl_strategy_no_客户端策略编号_缺失_必填
12000001_20055_entity_code_实体编码_不传_非必填
12000001_20055_entity_code_实体编码_传空值_非必填
10388101_8920_CUACCT_CODE_资产账户_缺失_必填
```

## Chinese Name Extraction

From XML `name` attribute: `"中文名_ENNAME"` → split on first `_`:
- cn_name = part before first `_`
- en_name = part after first `_`

Exception: Chinese characters may contain `_` bytes in UTF-8 — use `split('_', 1)`, NOT `rsplit`.

## File Naming

```
{func_id}_{interface_cn_name}.robot

Example: 12000001_策略委托.robot
         10388101_策略委托.robot
```
