# Full Test Analysis — May 21, 2026

## Full Test Results: 384 PASS / 555 FAIL (939 tests)

## Error Breakdown

| Error Type | Count | Root Cause | Fixable? |
|------------|-------|-----------|----------|
| `2101 非授权功能号` | 211 | 服务器账号无权限（业务层） | ❌ |
| `Missing key: cust_id` 等 | ~344 | field_map key 是 TEST* 而非真实英文字段名 | ⚠️ 需重新提取 docx |
| `Assertion fail (no msg)` | 69 | msgcode 不等于预期值（业务层） | ❌ |
| `Dictionary has no key 60180` | 2 | 业务层问题 | ❌ |

## Missing Key Details (Top 20)

| func_id | missing_key | count |
|---------|-------------|-------|
| ? | cust_id | 78 |
| ? | strategy_no | 40 |
| ? | strategy_code | 38 |
| ? | order_price | 30 |
| ? | cash_acct | 30 |
| ? | raw_order_sn | 20 |
| ? | trade_market | 20 |
| ? | security_acct | 18 |
| ? | stra_order_sn | 18 |
| ? | order_prop | 16 |
| ? | order_id | 16 |
| ? | trade_code | 14 |
| ? | cl_ord_id | 14 |
| ? | client_remark | 12 |
| ? | occur_date | 12 |
| ? | occur_time | 12 |
| ? | trig_price | 10 |
| ? | ret_info | 10 |
| ? | oldest_stra_order_sn | 10 |
| ? | ext_ord_id | 10 |

**Note**: func_id shows `?` because most test names don't start with `\d{8}_` pattern — the regex for extracting func_id from XML context failed for most cases.

## Confirmed Func IDs with Missing Keys

| func_id | missing_key | count |
|---------|-------------|-------|
| 12008991 | cust_id | 4 |
| 12008991 | ext_ord_id | 4 |
| 12008991 | stra_order_sn | 4 |
| 12008991 | trade_date | 4 |
| 12000019 | cust_id | 3 |
| 12000019 | cl_strategy_no | 2 |
| 12000019 | client_remark | 2 |
| 12000019 | strategy_no | 2 |
| 12000019 | strategy_code | 1 |
| 12000019 | operation_content | 1 |
| 12000031 | cash_acct | 4 |
| 12000031 | cash_acct_type | 1 |
| 12000031 | order_id | 1 |
| 12000031 | stra_order_sn | 1 |
| 12001004 | QUERY_FLAG | 2 |
| 12001004 | QUERY_NUM | 2 |
| 12001004 | cash_acct | 2 |
| 12001004 | cash_acct_type | 2 |
| 12001004 | strategy_code | 2 |
| 12001004 | INTEGER_ORGS | 1 |
| 12001004 | QUERY_POS | 1 |
| 12001004 | strategy_no | 1 |
| 12001004 | strategy_type | 1 |
| 12001004 | trade_code | 1 |
| 12001004 | trade_market | 1 |
| 12005001 | cash_acct | 2 |
| 12005001 | cash_acct_type | 2 |
| 12005001 | cust_id | 2 |
| 12005001 | cust_name | 1 |
| 12005001 | node_id | 1 |
| 12005001 | sub_sys_sn | 1 |
| 12009007 | cust_id | 2 |
| 12009008 | cust_id | 2 |
| 12009009 | cust_id | 2 |
| 12009010 | cust_id | 2 |

## Root Cause: field_map Keys Are TEST* Placeholders

Sample from `Get Params 12000019`:
```
TEST60004 → 60004
TEST60031 → 60031
TEST60000 → 60000
... (1026 total fields, almost all TEST* keys)
```

Should be:
```
cust_id → 60004
client_remark → 60031
cl_strategy_no → 60000
... (6–42 real fields per interface)
```

## Fix Required

1. Re-extract real English field names from `KS4_SES_策略业务接口.docx`
2. Regenerate all 48 `Get Params N` keywords with correct en_name keys in field_map
3. The SES docx path: `E:/金证上海总部/中金财富新策略执行平台/KSMP_SES_接口测试/KS4_SES_策略业务接口.docx`
