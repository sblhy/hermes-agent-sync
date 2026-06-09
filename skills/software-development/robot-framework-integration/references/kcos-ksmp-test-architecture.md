# KCOS/KSMP Robot Framework Test Architecture

## Core Pattern: Fixed + Business Params ARE SEPARATE

**Fixed parameters** and **business parameters** are **independent dictionaries**, NOT merged together.

```
Get Common Params → ${fixpram}   (11 fixed params: 8810..8816, 8821, 8823, 8826, 8920)
Get All Base Params → ${unfixpram} (ALL in_list fields, NO filtering)
```

These are passed separately to MaCliApiTest as fixpram and unfixpram.

## Get All Base Params — NO skip_fixes, NO filtering

```robot
Get All Base Params
    [Documentation]    Get ALL interface in_list fields (no filtering)
    [Arguments]    ${func_id}
    ${params}=    Create Dictionary
    ${res}=    Run Keyword    Get Interface ${func_id}
    ${field_map}=    Set Variable    ${res}[0]
    ${type_map}=    Set Variable    ${res}[2]
    ${in_list}=    Set Variable    ${res}[3]
    FOR    ${en}    IN    @{in_list}
        ${fix}=    Get From Dictionary    ${field_map}    ${en}
        ${typ}=    Get From Dictionary    ${type_map}    ${fix}
        ${ph}=    Get Placeholder By Type    ${fix}    ${typ}
        Set To Dictionary    ${params}    ${fix}    ${ph}
    END
    RETURN    ${params}
```

**Do NOT** filter/skip fixed params in Get All Base Params — iterate the full in_list. 
**Do NOT** use fix_list / Continue For Loop If for skippping.
Fixed params get overridden by business params — this is intentional, fixpram is separate at call time.

## Call Api Keywords — internally fetch fixed params

All three Call Api keywords (With Remove, With Empty, plain):
```robot
Call Api By Func Id With Remove
    [Arguments]    ${func_id}    ${params_dict}    ${remove_fix_id}
    ${fixpram}=    Get Common Params    ${func_id}       # fixed params fetched internally
    ${unfixpram}=    Set Variable    ${params_dict}       # business params from caller
    Remove From Dictionary    ${unfixpram}    ${remove_fix_id}
    ${server}=    Create Server Dict
    ${ret}=    Ma Cli Call Test    ${server}    ${func_id}    ${fixpram}    ${unfixpram}    B    B
    RETURN    ${ret}
```

## Business Keywords Architecture (business_keywords.robot) — LATEST VERSION

Each interface keyword accepts **unfixpram only** (business params). Fixed params are auto-fetched via Get Common Params internally.

```robot
业务接口调用
    [Arguments]    ${func_id}    ${unfixpram}    ${override_fixpram}=${EMPTY}
    [Documentation]    Auto-fetch fixed params via Get Common Params, support override
    ${fixpram}=    Get Common Params    ${func_id}
    Run Keyword If    $override_fixpram != '${EMPTY}'    Set To Dictionary    ${fixpram}    &{override_fixpram}
    ${server}=    Create Server Dict
    ${ret}=    Ma Cli Call Test    ${server}    ${func_id}    ${fixpram}    ${unfixpram}    B    B
    RETURN    ${ret}

接口_12000030_外部普通单下单
    [Arguments]    ${unfixpram}    ${override_fixpram}=${EMPTY}
    ${ret}=    业务接口调用    12000030    ${unfixpram}    ${override_fixpram}
    RETURN    ${ret}
```

**Usage in test cases:**
```robot
# Default — fixed params auto-fetched
${biz}=    Get All Base Params    12000030
${ret}=    接口_12000030_外部普通单下单    ${biz}

# Override specific fixed params
${biz}=    Get All Base Params    12000030
${overrides}=    Create Dictionary    8813    Web    8816    20260501
${ret}=    接口_12000030_外部普通单下单    ${biz}    ${overrides}
```

**Old approach REMOVED:**
- `业务接口调用` used to internally build fixpram (hardcoded) and split params_dict by str(k).startswith('8')
- This was inaccurate because 8-prefix fields like 8920/8992 are not all fixed params
- Now replaced with Get Common Params + clean separation

## Resource Files — init.robot REMOVED

Variables HOST, PORT, DEFAULT_CUACCT_CODE, DEFAULT_CUACCT_TYPE are defined **only** in `common.robot` Variables section.

`init.robot` was deleted — it duplicated HOST/PORT from common.robot and was referenced by 4 resource files. All references removed.

**RULE:** Keep variables in ONE file. Do NOT create separate init.robot — common.robot is the single source.

## Get Placeholder By Type — fixed_values for Biz-Valid Placeholders

```robot
Get Placeholder By Type
    [Arguments]    ${fix}    ${typ}
    ${fixed_values}=    Create Dictionary
    Set To Dictionary    ${fixed_values}    40    0       # SMALLINT for STK_BIZ_ACTION
    Set To Dictionary    ${fixed_values}    70    1       # INTEGER for CONFER_NUM
    Set To Dictionary    ${fixed_values}    207    0      # CHAR(1) for EXCHANGE
    Set To Dictionary    ${fixed_values}    625    00     # CHAR(2) for STKBD — 00 works, SH does NOT
    Set To Dictionary    ${fixed_values}    8826    0     # CHAR(1) for CUACCT_TYPE
    Set To Dictionary    ${fixed_values}    9101    0     # SMALLINT for ATTR_CODE → maps to 60134=0
    ...
```

**Key decisions per field:**

| FIX ID | Field | Type | Value | Notes |
|--------|-------|------|-------|-------|
| 625 | STKBD | CHAR(2) | `00` | `SH` FAILS — not recognized by KCOS |
| 207 | EXCHANGE | CHAR(1) | `0` | Exchange code |
| 8826 | CUACCT_TYPE | CHAR(1) | `0` | Fixed param |
| 9101 | ATTR_CODE | SMALLINT | `0` | Maps to 60134=0 (external normal order) |
| 8920 | CUACCT_CODE | VARCHAR | `1010010088` | Fixed param — need real account |
| 8813 | OP_CHANNEL | CHAR(1) | `0` | Fixed param |

## API Return Structure

MaCliApiTest returns:
```python
# Error case (msgcode != 0):
{'msgcode': N, 'msgtext': '错误描述'}
# Success case (msgcode == 0):
{'msgcode': 0, 'body': [{FIX_ID: value, ...}, ...]}
```

**NO top-level 'msgtext' field on success** — tests doing `Get From Dictionary ${ret} msgtext` on a success response will fail. On error the response only has `msgcode`+`msgtext` (no body). On success the response has `msgcode`+`body` (no msgtext). The `body` is always a list of dicts, each with FIX-ID-as-key.

**Business test assertion pattern** (verified against actual server):
```robot
${ret}=    ${keyword}    ${biz}
${msgcode}=    Get From Dictionary    ${ret}    msgcode
Should Be Equal As Integers    ${msgcode}    0    ${interface}失败: ${ret}[msgtext]
```
When msgcode ≠ 0, always check `${ret}[msgtext]` — never assume `${ret}[body]` exists.

## maAdapterKCos.xml — Counter Pass-Through Interface Analysis

### Encoding

The file is **GB2312** encoded — must be converted before parsing:

```bash
iconv -f gb2312 -t utf-8 'maAdapterKCos.xml' > 'maAdapterKCos_utf8.xml'
```

Then fix the XML declaration before ElementTree.parse():

```python
with open("maAdapterKCos_utf8.xml", "rb") as f:
    data = f.read()
data = data.replace(b'encoding="gb2312"', b'encoding="utf-8"')
with open("maAdapterKCos_fixed.xml", "wb") as f:
    f.write(data)
tree = ET.parse("maAdapterKCos_fixed.xml")
```

### XML Structure

```xml
<ma>
  <adapter type="KCOS::ADPCALL">
    <dicts>
      <dict name="KCos2Ses_StrategyCode">
        <item src="0" dst="0" remark="普通单" />
      </dict>
    </dicts>
    <functions />
    <modules>
      <module src="10301105" dst="12009500" type="0" debug="1">
        <input>
          <field src="8810" dst="8810" dict="" default="" remark="操作用户代码" />
          <field src="8920" dst="10025" dict="" default="" remark="资产账户->资金账户" />
          <field src="8826" dst="60173" dict="" default="0" remark="账户类型->资金账号类型" />
        </input>
        <output>
          <result set="1" />
          <result set="2" />
        </output>
      </module>
    </modules>
  </adapter>
</ma>
```

- `<modules>` = function-to-function mappings (KCOS→KSMP)
- `<input>` = field mappings: `src` (KCOS fix ID) → `dst` (KSMP fix ID)
- `<dict>` = value transformation dictionaries (e.g. strategy code, market, board mappings)
- `<field dict="KCos2Ses_StkBd">` means the field value is transformed using that dictionary

### 103xxxxx → 12009xxx Pass-Through Interfaces (20 total)

| 103 (KCOS) | 12009 (KSMP) | Name | Biz Fields |
|------------|-------------|------|-----------|
| 10301105 | 12009500 | 用户登陆 | 8 |
| 10301034 | 12009553 | 证券市值额度查询 | 1 |
| 10302001 | 12009200 | **普通委托透传** | 11 |
| 10302010 | 12009501 | 最大可交易数量计算 | 10 |
| 10303001 | 12009550 | 可用资金查询 | 3 |
| 10303002 | 12009551 | 可用股份查询 | 11 |
| 10303005 | 12009554 | 股东账户查询 | 8 |
| 10303131 | 12009552 | 可用资金查询(集中交易) | 4 |
| 10305015 | 12009502 | 资金划拨(集中交易) | 3 |
| 10305019 | 12009503 | 资金划拨(单账户双节点) | 3 |
| 10305107 | 12009504 | 股份划拨 | 0 (待完善) |
| 10309005 | 12009555 | 查询资金划拨流水 | 10 |
| 10321001 | 12009556 | 标的券信息查询 | 8 |
| 10321004 | 12009557 | 融资融券协议查询 | 4 |
| 10321010 | 12009558 | 特殊担保证券信息查询 | 6 |
| 10322001 | 12009559 | 融资融券直接还款 | 10 |
| 10323001 | 12009560 | 融资融券合约查询 | 15 |
| 10323006 | 12009561 | 信用客户资产负债查询 | 1 |
| 10323009 | 12009562 | 股份头寸查询 | 8 |
| 10323074 | 12009563 | 融资融券资金和信用额度查询 | 1 |

### Generating 12009xxx Field Definitions

Steps:
1. Parse maAdapterKCos.xml → extract module with src=103xxxxx, dst=12009xxx
2. Read existing field_definitions.robot for the 103xxxxx Get Interface keyword
3. For each `<field>` in `<input>`, look up the src fix ID's type from the 103xxxxx type_map
4. Generate the 12009xxx Get Interface keyword with the dst fix IDs and matched types
5. Fields with non-empty `default` attribute → optional (not added to req_list)
6. Fields with empty `default` attribute → required (added to req_list)
7. Common/header fields (8810-8826, 8920) from the adapter's input → SKIP (handled by Get Common Params)

### Pass-Through Business Test Pattern

For the forwarding interfaces (10388101→12000030 etc.), business tests with REAL data:

```robot
*** Keywords ***
Get 10388101 Success Params
    ${fixpram}=    Create Dictionary
    Set To Dictionary    ${fixpram}    8810    1010010088
    Set To Dictionary    ${fixpram}    8813    F    # 操作渠道(注意:不是0)
    ...
    RETURN    ${fixpram}

Get 10388101 Success Biz Params
    ${biz}=    Create Dictionary
    Set To Dictionary    ${biz}    8920    1010010088
    Set To Dictionary    ${biz}    448    A100022290    # 证券账户
    Set To Dictionary    ${biz}    207    1    # 交易所(1=上海)
    Set To Dictionary    ${biz}    625    10    # 交易板块(10=上海A股)
    Set To Dictionary    ${biz}    8842    100    # 证券业务
    Set To Dictionary    ${biz}    40    100    # 业务行为
    Set To Dictionary    ${biz}    48    600000    # 证券代码
    Set To Dictionary    ${biz}    38    1000    # 委托数量
    Set To Dictionary    ${biz}    44    9.35    # 委托价格
    Set To Dictionary    ${biz}    9101    0    # 属性代码(0=普通单)
    RETURN    ${biz}

*** Test Cases ***
10388101_12000030_业务_正常下单
    ${fixpram}=    Get 10388101 Success Params
    ${unfixpram}=    Get 10388101 Success Biz Params
    ${server}=    common.Create Server Dict    # NOTE: fully qualified - see Pitfall 8
    ${ret}=    Ma Cli Call Test    ${server}    10388101    ${fixpram}    ${unfixpram}    B    B
    Should Be Equal As Integers    ${ret}[msgcode]    0
```

Key real-data values for 10388101→12000030 (普通委托):
- 8813='F' (操作渠道, not '0' like other interfaces)
- 8827='8110' (委托来源)
- 8902='1010010088' (客户代码 → 客户号)
- 448='A100022290' (证券账户)
- 207='1' (交易所=上海, not '0'=深圳)
- 625='10' (交易板块=上海A股)
- 8842='100' (证券业务)
- 40='100' (业务行为)
- 48='600000' (浦发银行)
- 38='1000' (委托数量)
- 44='9.35' (委托价格)
- 9101='0' (属性代码=普通单, 适配器改写为12000030)

## Forwarding Test Case Pattern

```robot
10388101_12000030_入参验证_资产账户_8920_to_资金账户_10025
    [Documentation]    验证资产账户(FIX:8920)→资金账户(FIX:10025)从unfixpram删除后新接口返回-243003
    [Tags]    forwarding    required_field
    ${params}=    Get All Base Params    10388101
    ${ret}=    Call Api By Func Id With Remove    10388101    ${params}    8920
    ${msg_code}=    Get From Dictionary    ${ret}    msgcode
    ${msg_text}=    Get From Dictionary    ${ret}    msgtext
    Should Be Equal As Integers    ${msg_code}    -243003
    Should Contain    ${msg_text}    资金账户
```

**Naming convention:** `{老接口}_{新接口}_入参验证_{老字段中文}_{老FIX}_to_{新字段中文}_{新FIX}`
**File naming:** `转发_{接口名}-{老接口号}_转发_{新接口号}.robot`

## MaCliCallTest Parameter Conventions (2026-06-08)

### fixpram/unfixpram MUST be JSON strings

`MaCliCallTest` internally does:
```python
if isinstance(fixpram, str):
    dict_fixpram = json.loads(fixpram)   # str → dict with proper encoding
else:
    dict_fixpram = dict(fixpram)          # shallow copy, no encoding handling
```

**Always pass JSON strings**, not dicts. The `json.loads()` path handles gbk encoding properly.

Get keywords should return strings:
```robot
Get 10388101 Fix Params
    ${fixpram_dict}=    Evaluate    json.loads('''${FIX_COMMON}''')    json
    Set To Dictionary    ${fixpram_dict}    8815    10388101
    ${fixpram}=    Evaluate    json.dumps(${fixpram_dict}, ensure_ascii=False)    json
    RETURN    ${fixpram}          # ← JSON string

Get 10388101 Biz Params
    [Arguments]    ${group}=1
    RETURN    ${BIZ_10388101_${group}}     # ← raw JSON string
```

### functype: Q for query, B for business

```robot
# 查询接口 (10303001 资金查询等)
Ma Cli Call Test    ${server}    10303001    ${fixpram}    ${unfixpram}    B    Q

# 业务接口 (10388101 策略委托等)
Ma Cli Call Test    ${server}    10388101    ${fixpram}    ${unfixpram}    B    B
```

### JSON numeric types must use actual numbers

`MaCliCallTest` dispatches by Python type: str→SetValueS, int→SetValueN, float→SetValueD.
JSON values must be actual numbers for numeric fields:

```json
// WRONG — all strings, all dispatched to SetValueS
{"38":"100","44":"12.50","625":"1","8842":"100"}

// CORRECT — numbers dispatched to SetValueN/SetValueD
{"38":100,"44":12.5,"625":1,"8842":100}
```

### Multi-Scenario Data Group Pattern

Each interface's test_data file stores scenarios as JSON strings:

```robot
# test_data/10388101_策略委托_test_data.robot
*** Variables ***
${BIZ_10388101_1}    {"207":1,"38":100,"40":100,"44":12.5,"48":"000001","625":0,...}
${BIZ_10388101_2}    {"207":1,"38":200,"40":100,"44":9.35,"48":"600000","625":1,...}
${BIZ_10388101_3}    {"207":1,"38":1,"40":100,"44":12.5,...}
```

Negative tests (Remove From Dictionary) temporarily parse→modify→re-serialize:
```robot
${unfixpram_str}=    Get 10388101 Biz Params    1
${unfixpram}=    Evaluate    json.loads('''${unfixpram_str}''')    json
Remove From Dictionary    ${unfixpram}    38
${unfixpram_str}=    Evaluate    json.dumps(${unfixpram}, ensure_ascii=False)    json
```

### Naming Consistency Rule

Test case name, file name, and test_data file name MUST use the same Chinese prefix:

```
文件:  10302010_最大可交易数量计算_业务测试.robot
数据:  10302010_最大可交易数量计算_test_data.robot
用例:  10302010_最大可交易数量计算_正常买入_深圳
      10302010_最大可交易数量计算_涨停价买入
      10302010_最大可交易数量计算_缺少业务行为
```

Chinese name is extracted from the business test file name: `{fid}_{cn_name}_业务测试.robot`.

## Known Pitfalls

### 1. Avoid startswith('8') for fixed param detection
Fixed params (8810..8920) happen to start with '8', but so do busines params like 8920, 8992, 8826.
**Always use an explicit fixed param list:** `str($fix) in ['8810','8811','8812','8813','8814','8815','8816','8821','8823','8826','8920']`

### 2. Avoid Log inside FOR loops
User strongly dislikes: `${is_common}= Evaluate ...` inside FOR loops.
**Use inline expression instead:** `Continue For Loop If    ${is_skip}` with a single Evaluate, no Log.

### 3. RF 6.x Evaluate variable syntax
- Use `$fix` (not `${fix}`) inside Evaluate expressions
- Boolean RF variables like `$is_char1` are correctly substituted as Python booleans
- Dict variables like `$params` are correctly substituted as Python dicts
- Use `$x in $d` to check dict key membership

### 4. Dictionary Should Contain Key does NOT support THEN/ELSE
```robot
# WRONG:
${result}=    Dictionary Should Contain Key    ${d}    k    THEN    Set Variable    True

# CORRECT:
${is_exists}=    Evaluate    $k in $d
```

### 5. Remove From Dictionary modifies in-place
`Remove From Dictionary ${dict} ${key}` modifies the dict directly. It does NOT return a new dict.

### 6. Tests deleting fixed-param fields (8920, 8826, 9101, 8813) expect -243003 but get 0
These tests FAIL by design (user chose to keep -243003 expectation). Fixed params have defaults that prevent "field required" errors.

### 8. Keyword `Create Server Dict` defined twice — use fully-qualified name

`Create Server Dict` is defined in BOTH `common.robot` AND `business_keywords.robot`. When a test file imports `common.robot` (which itself `Resource`s `business_keywords.robot`), calling `Create Server Dict` directly is **ambiguous**:

```
Multiple keywords with name 'Create Server Dict' found. Give the full name:
    business_keywords.Create Server Dict
    common.Create Server Dict
```

**Fix:** Use the fully qualified name:
```robot
${server}=    common.Create Server Dict
```

This is needed when calling from forwarding test files (which import common.robot). It's NOT needed when calling from within common.robot itself — RF resolves intra-file names first.

### 9. Avoid second `*** Test Cases ***` section in same file
DO NOT duplicate HOST/PORT in both init.robot and common.robot. Keep all variables in common.robot only.

## Fixed Values for Placeholder Generation (Get Placeholder By Type)

Current fixed_values map (common.robot Get Placeholder By Type):

| FIX ID | Field | Type | Value | Notes |
|--------|-------|------|-------|-------|
| 625 | STKBD | CHAR(2) | `00` | 深圳A股 (not `SH`, not `XX`) |
| 207 | EXCHANGE | CHAR(1) | `0` | Exchange code |
| 8826 | CUACCT_TYPE | CHAR(1) | `0` | Fixed param |
| 9101 | ATTR_CODE | SMALLINT | `0` | Maps to 60134=0 |
| 40 | ORD_TYPE | SMALLINT | `0` | Order type default |
| 70 | CONFER_NUM | INTEGER | `1` | |
| 9148 | (various) | CHAR(1) | `0` | |
| 60003 | CHANNEL | VARCHAR | `0` | |
| 60005 | TRADE_MARKET | CHAR(1) | `0` | 0=深圳, 1=上海 |
| 60173 | CASH_ACCT_TYPE | CHAR(1) | `0` | |
| 60180 | TRADE_BOARD | VARCHAR(4) | `00` | 交易板块(深圳A股) — added 2026-05-28 |

**Rule:** Any field whose value is validated server-side must have a fixed_values entry. Without it, VARCHAR fields get `TEST_{fix_id}` which fails business validation.

## XML-Driven Test Generation (KS4_SES / KCOS Interface XML)

When `KS4_SES_策略业务接口.xml` (dated variant) is updated, regenerate tests from it.

### English Name Extraction

Parse XML with:
```python
raw_name = f.get("name","")                    # "资金账户_cash_acct"
en_name = raw_name.split("_", 1)[1]            # "cash_acct" — split on FIRST underscore
cn_name = raw_name.split("_", 1)[0]            # "资金账户"
```

**CRITICAL:** Use `split("_", 1)[1]`, NOT `split("_")[-1]` — the latter breaks on multi-part names like `cli_reference_1`, `cl_strategy_no`.

### Get Interface N Keyword Format

```robot
Get Interface 12000001
\t${field_map}=    Create Dictionary
\t${cn_map}=    Create Dictionary
\t${type_map}=    Create Dictionary
\t${in_list}=    Create List
\t${req_list}=    Create List
\tSet To Dictionary    ${field_map}    cash_acct    10025
\tSet To Dictionary    ${cn_map}    cash_acct    资金账户
\tSet To Dictionary    ${type_map}    10025    VARCHAR(20)
\tAppend To List    ${in_list}    cash_acct
\tAppend To List    ${req_list}    cash_acct
\tRETURN    ${field_map}    ${cn_map}    ${type_map}    ${in_list}    ${req_list}
```

### Test File Generation Pattern

Each interface gets `{short_name}_业务测试.robot` with 2 tests:

**1. 正常提交** — override ALL business-significant fields with real values:
```robot
${biz}=    Get All Base Params    12000001
Set To Dictionary    ${biz}    60004    ${REAL_CUST_ID}
Set To Dictionary    ${biz}    10025    ${REAL_CASH_ACCT}
Set To Dictionary    ${biz}    60173    ${REAL_CASH_ACCT_TYPE}
Set To Dictionary    ${biz}    60180    00
...
${ret}=    接口_12000001_策略委托    ${biz}
Should Be Equal As Integers    ${ret}[msgcode]    0
```

**2. 必填缺失** — remove first required field, expect failure.

### Keyword Name Matching

Use a KW_MAP dict matching business_keywords.robot exactly:
```python
KW_MAP = {
    "12000019": "接口_12000019_策略人工干预",       # NOT "...人工干预接口"
    "12009000": "接口_12009000_柜台下单委托请求",
    "12009103": "接口_12009103_证券交易大约可买获取",
}
```

### Dryrun vs Execution

- **Dryrun** (--dryrun): validates syntax and keyword refs only. Runs via Windows Python subprocess.
- **Execution** (no --dryrun): hits real server. Placeholder values (TEST_xxx, integer=1) fail business validation for most interfaces. Only 12000030 with full field overrides gets msgcode=0.

## Interface Inventory (2026-05-28)

54 interfaces total. Status: ✅ = in field_definitions.robot, 🆕 = added 2026-05-28.

| FID | Name | IN | OUT | Status |
|-----|------|----|-----|--------|
| 12000001 | 策略委托 | 30 | 21 | ✅ |
| 12000003 | 策略撤销 | 7 | 10 | ✅ |
| 12000005 | 策略改单 | 18 | 10 | ✅ |
| 12000007 | 策略启停 | 8 | 10 | ✅ |
| 12000009 | 策略撤子单 | 9 | 9 | ✅ |
| 12000019 | 策略人工干预接口 | 6 | 5 | ✅ |
| 12000030 | 外部普通单下单 | 28 | 17 | ✅ (2026-05-28 updated) |
| 12000031 | 外部普通单撤单 | 4 | 9 | ✅ |
| 12000033 | 外部普通单应答 | 11 | 0 | ✅ |
| 12000034 | 外部普通单成交推送 | 30 | 0 | 🆕 |
| 12000035 | 外部普通单撤单应答 | 11 | 0 | 🆕 |
| 12000997 | 手工发布事件 | 2 | 0 | ✅ |
| 12000998 | 策略补子单回报 | 7 | 10 | ✅ |
| 12000999 | 行情回放 | 23 | 0 | ✅ |
| 12001001 | 策略查询 | 13 | 38 | ✅ |
| 12001003 | 子委托查询 | 9 | 47 | ✅ |
| 12001004 | 委托查询 | 11 | 47 | ✅ |
| 12001005 | 成交查询 | 13 | 35 | ✅ |
| 12002001 | 历史策略查询 | 15 | 38 | ✅ |
| 12002003 | 历史委托查询 | 12 | 47 | ✅ |
| 12002005 | 历史成交查询 | 15 | 35 | ✅ |
| 12005001 | 资金账户开户 | 6 | 6 | ✅ |
| 12005002 | 资产用户查询 | 7 | 9 | 🆕 |
| 12005003 | 账户策略权限查询 | 8 | 12 | 🆕 |
| 12005004 | 账户策略权限修改 | 7 | 0 | 🆕 |
| 12008001 | 策略平台委托请求 | 42 | 0 | ✅ |
| 12008002 | 策略平台委托应答 | 14 | 0 | ✅ |
| 12008003 | 策略平台撤单请求 | 19 | 0 | ✅ |
| 12008004 | 策略平台撤单应答 | 14 | 0 | ✅ |
| 12008005 | 策略平台改单请求 | 21 | 0 | ✅ |
| 12008006 | 策略平台改单应答 | 13 | 0 | ✅ |
| 12008010 | 登录成功更新 | 6 | 0 | 🆕 |
| 12008989 | 更新订单查询索引表 | 4 | 0 | ✅ |
| 12008990 | 策略平台补委托 | 35 | 0 | ✅ |
| 12008991 | 更新策略委托表"外部订单编号" | 4 | 0 | ✅ |
| 12008994 | T0交易母单状态推送 | 10 | 0 | ✅ |
| 12008995 | 篮子接口ACK | 24 | 0 | ✅ |
| 12008997 | 更新策略内部状态表 | 12 | 0 | ✅ |
| 12008998 | 更新strategy_entity表 | 27 | 21 | ✅ |
| 12008999 | 策略平台成交推送 | 33 | 0 | ✅ |
| 12009000 | 柜台下单委托请求 | 26 | 7 | ✅ |
| 12009001 | 柜台撤单请求 | 16 | 7 | ✅ |
| 12009002 | 柜台改单请求 | 17 | 7 | ✅ |
| 12009003 | 资金查询请求 | 0 | 0 | 🆕 (empty) |
| 12009004 | 持仓查询请求 | 0 | 0 | 🆕 (empty) |
| 12009005 | 下单试算 | 0 | 0 | 🆕 (empty) |
| 12009006 | 改单试算 | 0 | 0 | 🆕 (empty) |
| 12009007 | 查询柜台委托信息(检漏) | 11 | 16 | ✅ |
| 12009008 | 查询柜台委托流水(检漏) | 11 | 40 | ✅ |
| 12009009 | 查询柜台成交流水(检漏) | 8 | 21 | ✅ |
| 12009010 | 查询柜台委托(捡委托) | 8 | 24 | ✅ |
| 12009100 | T0柜台下单委托请求 | 26 | 7 | ✅ |
| 12009103 | 证券交易大约可买获取 | 13 | 7 | ✅ |
| 12009999 | 柜台成交推送 | 26 | 0 | ✅ |
| 12009200 | 普通委托透传 | 11 | 0 | 🆕 2026-05-28 (adapter) |
| 12009500 | 用户登陆 | 8 | 0 | 🆕 2026-05-28 (adapter) |
| 12009501 | 最大可交易数量计算 | 10 | 0 | 🆕 2026-05-28 (adapter) |
| 12009502 | 资金划拨集中交易 | 3 | 0 | 🆕 2026-05-28 (adapter) |
| 12009503 | 资金划拨单账户双节点 | 3 | 0 | 🆕 2026-05-28 (adapter) |
| 12009504 | 股份划拨 | 0 | 0 | 🆕 2026-05-28 (adapter/empty) |
| 12009550 | 可用资金查询 | 3 | 0 | 🆕 2026-05-28 (adapter) |
| 12009551 | 可用股份查询 | 11 | 0 | 🆕 2026-05-28 (adapter) |
| 12009552 | 可用资金查询集中交易 | 4 | 0 | 🆕 2026-05-28 (adapter) |
| 12009553 | 证券市值额度查询 | 1 | 0 | 🆕 2026-05-28 (adapter) |
| 12009554 | 股东账户查询 | 8 | 0 | 🆕 2026-05-28 (adapter) |
| 12009555 | 查询资金划拨流水 | 10 | 0 | 🆕 2026-05-28 (adapter) |
| 12009556 | 标的券信息查询 | 8 | 0 | 🆕 2026-05-28 (adapter) |
| 12009557 | 融资融券协议查询 | 4 | 0 | 🆕 2026-05-28 (adapter) |
| 12009558 | 特殊担保证券信息查询 | 6 | 0 | 🆕 2026-05-28 (adapter) |
| 12009559 | 融资融券直接还款 | 10 | 0 | 🆕 2026-05-28 (adapter) |
| 12009560 | 融资融券合约查询 | 15 | 0 | 🆕 2026-05-28 (adapter) |
| 12009561 | 信用客户资产负债查询 | 1 | 0 | 🆕 2026-05-28 (adapter) |
| 12009562 | 股份头寸查询 | 8 | 0 | 🆕 2026-05-28 (adapter) |
| 12009563 | 融资融券资金和信用额度查询 | 1 | 0 | 🆕 2026-05-28 (adapter) |

## Project Files

| File | Content |
|------|---------|
| `common.robot` | Core keywords: Get Common Params, Get All Base Params, Call Api By Func Id/Remove/Empty, Get Placeholder By Type, Create Server Dict. Variables: HOST, PORT, DEFAULT_CUACCT_CODE, DEFAULT_CUACCT_TYPE. |
| `field_definitions.robot` | 71 interfaces — each `Get Interface N` returns field_map, cn_map, type_map, in_list, req_list |
| `business_keywords.robot` | 44 interface keywords, each accepting `${unfixpram} ${override_fixpram}=${EMPTY}` with auto-fixed-params |
| `old_to_new_mapping.robot` | 8 KCOS→KSMP field mappings (FIX→FIX format) |
| `转发_*.robot` | 8 forwarding test files (~30 test cases total) |
