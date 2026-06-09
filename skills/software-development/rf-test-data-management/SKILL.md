---
name: rf-test-data-management
description: Extract real business test data from API tool logs (MaCliApiTest), generate per-interface RF variable files with multi-group support, integrate into common.robot, and refactor business tests to fixpram/unfixpram + Ma Cli Call Test pattern.
version: 0.1.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [robot-framework, test-data, api-log, variable-management]
    related_skills: [rf-test-suite-review, robot-framework-integration, xml-rf-test-generation]
---

# RF Test Data Management

Extract real business data from MaCliApiTest API tool logs, generate per-interface Robot Framework variable files, integrate into the test suite, and refactor business tests to the fixpram/unfixpram + `Ma Cli Call Test` calling convention.

## When to load

- "从日志提取测试数据" / "补充真实数据" / "生产环境入参"
- "变量文件" / "test_data" / "多组测试数据"
- Refactoring business tests to use fixpram/unfixpram separation

## Prerequisites

- MaCliApiTest log file (e.g. `maCliApi0000.log`) at a known path
- RF test suite with `robot_tests_win/` directory containing `common.robot`, `business_keywords.robot`, `field_definitions.robot`
- Business test directory `robot_tests_win/业务测试/`

## Workflow

### Phase 1 — Parse API log

The MaCliApiTest log format (encoding: gbk):

```
[timestamp][thread][...] sync call begin:send request msg success, funcid:10388101, msgid:..., size:..., handle:...
[timestamp][thread][...] 000003120457 MAP01BR0 ...03706{"8810":"108710000401","8811":"1",...,"48":"600519",...}
[timestamp][thread][...] ...03706{"t0":[{"8819":"业务请求已接受","8817":"0"}],"t1":[...]}
[timestamp][thread][...] sync call end:receive answer msg success, funcid:10388101, ...
```

Key patterns:
- **Request line**: contains `sync call begin`, `funcid:XXXXXXXX`
- **Request JSON**: `03706{...}` on same line or next line, contains `"8810"` (fixed header field)
- **Response JSON**: `03706{...}` on a separate line, contains `"t0"` and `"t1"` arrays
- **Failures**: `receive answer message fail`, `code:XXX`

**Parsing strategy** (Python with gbk encoding):

```python
import re, json

FIXED = {'8810','8811','8812','8813','8815','8821','8826','8920','8902','8899','8901','8911'}

with open(log_path, 'r', encoding='gbk', errors='ignore') as f:
    lines = f.readlines()

log_requests = {}  # funcid -> list of {fixid: value}
pending_fid = None

for i, line in enumerate(lines):
    if 'sync call begin' in line and 'funcid:' in line:
        m = re.search(r'funcid:(\d+)', line)
        if m:
            pending_fid = m.group(1)
            # Try same-line extraction first
            rm = re.search(r'03706(\{.*\})\s*$', line)
            if rm:
                try:
                    req = json.loads(rm.group(1))
                    biz = {k: v for k, v in req.items() if k not in FIXED}
                    log_requests.setdefault(pending_fid, []).append(biz)
                except: pass
        continue
    
    # Multi-line: next line might contain the request data
    dm = re.search(r'03706(\{.*\})', line)
    if dm and pending_fid:
        try:
            data = json.loads(dm.group(1))
        except: continue
        if '8810' in data:  # Request data (not response)
            biz = {k: v for k, v in data.items() if k not in FIXED}
            log_requests.setdefault(pending_fid, []).append(biz)
```

**Pitfall**: The log file may be rotated. Always check file size first — a 88KB file is a recent short session, while 3.7MB is a full session with dozens of interfaces. If the log was rotated, warn the user that historical data is lost.

### Phase 2 — Cross-reference with RF test interfaces

Extract all interface IDs from RF test files:

```python
import os, re

base = r"E:\金证上海总部\...\robot_tests_win"
rf_funcids = set()
for root, dirs, files in os.walk(base):
    for f in files:
        if f.endswith('.robot'):
            m = re.match(r'(\d{5,})', f)
            if m: rf_funcids.add(m.group(1))
```

Cross-reference:
- **Matched**: RF interface has log data → generate variable file
- **Unmatched KCOS**: RF interface exists but no log data → mark as "需API工具执行"
- **Unmatched SES**: All 12xxxxx series — the KCOS log never contains SES data → "需SES平台日志"
- **Log-only**: Interface in log but no RF test → flag for potential test gap

**Log rotation warning**: Before extraction, check file size. A ~88KB log is a recent short session; ~3.7MB is a full session with dozens of interfaces. If the log was rotated (file size drops significantly), historical data is lost — **re-run the API tool** to regenerate calls for missing interfaces.

### Phase 3 — Generate variable files

**Directory structure**:
```
robot_tests_win/test_data/
├── __init__.robot       ← Public fixed params (FIX_8810~FIX_8920)
├── 10301105_xxx_test_data.robot
├── 10302010_xxx_test_data.robot
└── ...
```

**`__init__.robot`** — shared fixed params, loaded once by common.robot:

```robot
*** Variables ***
${FIX_8810}    108710000401
${FIX_8811}    1
${FIX_8812}    PC;IIP=183.233.230.227
${FIX_8813}    F
${FIX_8821}    1087
${FIX_8826}    3
${FIX_8920}    108780000401
${FIX_8902}    108710000401    # 默认客户代码
```

**Per-interface file** — multi-group format:

```robot
*** Variables ***
# ===== 数据组1 =====
${BIZ_10388101_1_48}    600519
${BIZ_10388101_1_44}    12.90
${BIZ_10388101_1_38}    100
...

# ===== 默认（第1组，向后兼容）=====
${BIZ_10388101_48}    600519
${BIZ_10388101_44}    12.90
...

# ===== 数据组2（模板，修改值后取消注释）=====
# ${BIZ_10388101_2_48}    600000
```

**Rules**:
- `${BIZ_fid_N_FIXID}` — group N, fixid FIXID
- `${BIZ_fid_FIXID}` — default alias for group 1 (backward compatible)
- **NO duplicate variables across files** — `${FIX_8815}` (funcid) goes in `Get XXX Fix Params` keyword, NOT in variable files
- **NO `${FIX_8902}` in individual files** — use `__init__.robot` default; override in business test's `*** Variables ***` if the interface needs a different customer code
- Per-interface FIX params (like `${FIX_8911}`) that only appear in one file are OK

### Phase 4 — Integrate into common.robot

Add Resource imports after `field_definitions.robot`:

```robot
Resource          field_definitions.robot

# ===== 接口测试变量数据（日志提取）=====
Resource          test_data/__init__.robot
Resource          test_data/10301105_前端登录_test_data.robot
Resource          test_data/10302010_普通委托下单_test_data.robot
...
```

**Restore fallback variables** for interfaces without test_data:

```robot
${REAL_CUST_ID}    1010010088
${REAL_CASH_ACCT}    1010010088
${REAL_CASH_ACCT_TYPE}    0
${REAL_TRADE_CODE}    600519
```

### Phase 5 — Generate business keywords

For each interface, add two keywords to `business_keywords.robot`:

```robot
Get 10388101 Fix Params
    [Documentation]    返回10388101(策略委托)固定入参（来自日志公共数据）
    ${fixpram}=    Create Dictionary
    Set To Dictionary    ${fixpram}    8810    ${FIX_8810}
    Set To Dictionary    ${fixpram}    8811    ${FIX_8811}
    Set To Dictionary    ${fixpram}    8812    ${FIX_8812}
    Set To Dictionary    ${fixpram}    8813    ${FIX_8813}
    Set To Dictionary    ${fixpram}    8821    ${FIX_8821}
    Set To Dictionary    ${fixpram}    8826    ${FIX_8826}
    Set To Dictionary    ${fixpram}    8920    ${FIX_8920}
    Set To Dictionary    ${fixpram}    8902    ${FIX_8902}
    Set To Dictionary    ${fixpram}    8815    10388101
    RETURN    ${fixpram}

Get 10388101 Biz Params
    [Documentation]    返回10388101(策略委托)业务入参（来自日志提取数据）
    [Arguments]    ${group}=1
    ${biz}=    Create Dictionary
    Set To Dictionary    ${biz}    48    ${BIZ_10388101_${group}_48}
    Set To Dictionary    ${biz}    44    ${BIZ_10388101_${group}_44}
    ...
    RETURN    ${biz}
```

**For interfaces without BIZ data**, the Biz Params keyword returns an empty dict:

```robot
Get 10303001 Biz Params
    [Arguments]    ${group}=1
    ${biz}=    Create Dictionary
    # 日志中暂无业务字段，请手动添加
    # Set To Dictionary    ${biz}    FIXID    ${BIZ_10303001_${group}_FIXID}
    RETURN    ${biz}
```

### Phase 6 — Rewrite business test files

Target pattern (matching reference `10388101_12000030_业务_正常下单`):

```robot
*** Settings ***
Library           Collections
Library           MaCliApiTest
Resource          ../common.robot

*** Test Cases ***

10388101_策略委托_正常提交
    [Documentation]    使用日志真实数据，验证策略委托成功
    [Tags]    business    positive
    ${fixpram}=    Get 10388101 Fix Params
    ${unfixpram}=    Get 10388101 Biz Params
    ${server}=    common.Create Server Dict
    ${ret}=    Ma Cli Call Test    ${server}    10388101    ${fixpram}    ${unfixpram}    B    B
    Log    ret=${ret}
    ${msgcode}=    Get From Dictionary    ${ret}    msgcode
    Run Keyword If    ${msgcode} != 0    Should Not Be Equal As Integers    ${msgcode}    -243109    ${ret}[msgtext]
    common.Verify Out Params Structure    10388101    ${ret}

10388101_策略委托_正常提交_缺少委托数量
    [Documentation]    验证必填字段[委托数量]缺失时接口拒绝
    [Tags]    business    negative
    ${fixpram}=    Get 10388101 Fix Params
    ${unfixpram}=    Get 10388101 Biz Params
    Remove From Dictionary    ${unfixpram}    38
    ${server}=    common.Create Server Dict
    ${ret}=    Ma Cli Call Test    ${server}    10388101    ${fixpram}    ${unfixpram}    B    B
    Log    ret=${ret}
    ${msgcode}=    Get From Dictionary    ${ret}    msgcode
    Should Not Be Equal As Integers    ${msgcode}    0    缺少必填字段应返回错误
```

**Required field mapping** (for negative cases) — maintain a per-interface list:

```python
REQUIRED_FIELDS = {
    '10388101': [('38', '委托数量'), ('40', '业务活动'), ('48', '证券代码'), ('44', '委托价格')],
    '10302010': [('40', '业务行为'), ('8902', '客户代码'), ('8920', '资产账户')],
    ...
}
```

## Anti-patterns

- **Don't define `${FIX_8815}` in test_data files** — it's the funcid, set by `Get XXX Fix Params`
- **Don't define `${FIX_8902}` in per-interface files if equal to default** — use `__init__.robot` default
- **Don't mix old and new format** in the same file — all test cases must use `Ma Cli Call Test` + fixpram/unfixpram
- **Don't use `Call Api By Func Id`** — deprecated in favor of `Ma Cli Call Test`
- **Don't keep `${REAL_*}` variables in refactored files** — these are fallback-only for unintegrated interfaces
- **Don't treat empty data files as errors** — query-only interfaces (e.g., 10321001, 10323001) have no business fields in the log, only fixed params. Their variable files are expected empty stubs.

## Variable naming convention

| Prefix | Source | Example | Scope |
|--------|--------|---------|-------|
| `${FIX_*}` | `__init__.robot` | `${FIX_8810}` | All interfaces |
| `${BIZ_fid_N_FIXID}` | Per-interface file | `${BIZ_10388101_1_48}` | Interface-specific, group N |
| `${BIZ_fid_FIXID}` | Per-interface file (alias) | `${BIZ_10388101_48}` | Backward compat, = group 1 |
| `${REAL_*}` | `common.robot` fallback | `${REAL_CUST_ID}` | Unintegrated interfaces only |

## Related

- `rf-test-suite-review` — review generated test files for quality
- `xml-rf-test-generation` — generate Get Interface blocks from XML
- `robot-framework-integration` — RF coding patterns (Evaluate, IF, FOR)

## References

- `references/kcos-business-type-security-support.md` — KCOS business type (STK_BIZ) validation and how to find securities supporting specific operations (e.g., ETF网下股票认购 募集期限制)
