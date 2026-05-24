# Robot Test Results — Interpretation Guide

## How to Read output.xml Results

Robot's output XML does NOT use `status` attribute directly on the `<test>` element.
You must look INSIDE the `<test>` element for a `<status status="PASS|FAIL">` child element.

```python
def get_test_status(t):
    for child in t:
        if child.tag.endswith('status'):
            return child.attrib.get('status')
    return 'MISSING'
```

- `t.get('status')` on the `<test>` element itself always returns `None`.
- Searching by `t.attrib.get('status')` without drilling into children gives wrong results.

## Test Failure Classification Pattern

When analyzing Robot XML output, failures always fall into these categories:

### Category 1: `${var}[index]` on a dict — WRONG syntax
**Error**: `Dictionary '${ret}' has no key '1'`
**Cause**: `${ret}` is a `dict` returned by `MaCliCallTest`, but test code uses list-index syntax.
**Fix**: Use `Get From Dictionary    ${ret}    msgcode`

### Category 2: `INFO: Key 'X' not found` + API returns -243003 — SILENT Remove From Dictionary
**Error pattern**: Log shows `INFO: Key 'cl_strategy_no' not found` but test continues, then API returns -243003.
**Cause**: `Remove From Dictionary` logs at INFO level (not ERROR/WARN) and silently leaves dict unchanged when key absent.
**Fix**: Ensure `Get Base Params` returns the complete field set BEFORE any `Remove From Dictionary` calls.

### Category 3: -243003 == -243003 — Field marked "non-required" but server requires it
**Error**: `Should Not Be Equal As Integers    ${msg_code}    -243003` FAILS because server returned -243003.
**Cause**: Test data marks field as optional; server marks it required. This is a test data design error, NOT a code bug.
**Server msgtext patterns**:
- `功能入参[开始日期]不能为空` — query date field required
- `功能入参[订单类型]不能为空` — order type field required
- `功能入参[查询账号标识]不能为空` — account ID field required
- `功能入参[客户订单号]不能为空` — client order no required
- `功能入参[操作内容]不能为空` — operation content required

### Category 4: 2101 != -243003 — Account permission issue
**Error**: API returns `msgcode=2101 msgtext='非授权功能号:XXXXXXXX'` instead of expected -243003.
**Cause**: Current account has no permission for this interface. This is an account/permission issue, NOT a test bug.
**Interface codes affected**: 12000998, 12008001, 12008002, 12008003.

## Baseline Test Results (May 2026, after yml-data migration fix)

After migrating `base_params.yaml` field data into `common.robot` `Get Base Params` keywords:

| Metric | Count |
|--------|-------|
| Total tests | 290 |
| Passed | 160 (55%) |
| Failed | 130 (45%) |

### Failure breakdown

| Type | Count | Root Cause |
|------|-------|------------|
| Type A: -243003 == -243003 | 92 | Field marked non-required in test data, but server requires it |
| Type B: 2101 != -243003 | 38 | Account lacks permission for this interface |

### Per-interface failure distribution

**Type A (field-required mismatch):**
| Interface | Failures |
|-----------|----------|
| 12000030 外部普通单下单 | 24 |
| 12001001 策略查询 | 18 |
| 12002005 历史成交查询 | 18 |
| 12001003 子委托查询 | 14 |
| 12002003 历史委托查询 | 12 |
| 12000019 策略人工干预 | 6 |

**Type B (account permission):**
| Interface | Failures |
|-----------|----------|
| 12008001 策略平台委托请求 | 17 |
| 12000998 策略补子单回报 | 8 |
| 12008003 策略平台撤单请求 | 7 |
| 12008002 策略平台委托应答 | 6 |

## Key Insight: `Remove From Dictionary` Is INFO-Level Silent

When `Remove From Dictionary ${params} optional_field` is called but `optional_field` is NOT in `${params}`:
1. Robot logs: `INFO: Key 'optional_field' not found`
2. `${params}` remains UNCHANGED
3. Test continues as if nothing happened
4. API call proceeds with the field STILL IN `${params}`
5. If the field is supposed to be missing for this test case, the test silently passes the wrong data

This is frequently misdiagnosed as an API error. The smoking gun is the `INFO: Key 'X' not found` message immediately preceding an unexpected API response.
