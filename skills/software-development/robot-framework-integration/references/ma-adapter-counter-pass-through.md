# maAdapterKCos.xml — Counter Pass-Through Interface Test Generation

## Source XML

`maAdapterKCos.xml` (GB2312 encoded) — defines KCOS→KSMP adapter configuration in `<adapter type="KCOS::ADPCALL">`.

### Encoding Fix

Python ElementTree cannot parse GB2312. Convert before parsing:

```python
with open("maAdapterKCos.xml", "rb") as f:
    data = f.read()
data = data.replace(b'encoding="gb2312"', b'encoding="utf-8"')
with open("fixed.xml", "wb") as f:
    f.write(data)
tree = ET.parse("fixed.xml")
```

## XML Structure

```xml
<ma>
  <adapter type="KCOS::ADPCALL">
    <dicts>
      <dict name="KCos2Ses_StkEx">        <!-- Dictionary transforms -->
        <item src="0" dst="0" remark="深圳"/>
        <item src="1" dst="1" remark="上海"/>
      </dict>
    </dicts>
    <modules>
      <module src="10301105" dst="12009500" type="0" debug="1">  <!-- src→dst mapping -->
        <input>
          <field src="8920" dst="10025" dict="" default="" remark="资产账户->资金账户"/>
          <!-- dict="" → direct passthrough (no transform)
               dict="DictName" → use dict for value mapping
               default="" → required (no default)
               default="X" → optional (has server-side default) -->
        </input>
        <output>
          <result set="1"/>   <!-- 1 = single result, 2 = multiple results -->
          <result set="2"/>
        </output>
      </module>
    </modules>
  </adapter>
</ma>
```

## Field Mapping Rules

| src prefix | Meaning | Action |
|-----------|---------|--------|
| 8810-8920 | Common/header params | Skip — fetched via Get Common Params |
| Other | Business fields | Map to dst fix ID with type from src KCOS field |

**Common fields to skip:** `8810, 8811, 8812, 8813, 8814, 8821, 8823, 8826, 8920`

### Field Type Inference

The 103xxxxx (KCOS) interfaces have type definitions in `field_definitions.robot`. Extract with:

```python
kcos_types = {}
for m in re.finditer(r"Get Interface (103\d{5})\n(.*?)(?=\nGet Interface \d{8}|\Z)", fdef, re.DOTALL):
    fid = m.group(1); block = m.group(2)
    types = dict(re.findall(r'Set To Dictionary\s+\${type_map}\s+(\d+)\s+(\S+)', block))
    kcos_types[fid] = types
```

Then for each `<field src="X" dst="Y">`, the destination field Y gets `type = kcos_types[src_fid].get(X, "VARCHAR(64)")`.

### Required vs Optional Determination

- `default=""` → **required** (server will reject if missing → add to req_list)
- `default="X"` (non-empty) → **optional** (server has default → omit from req_list)

## 20 Counter Pass-Through Interfaces

| KCOS (103) → SES (12) | Name | Biz Fields | Description |
|----------------------|------|-----------|-------------|
| 10301105 → 12009500 | 用户登陆 | 8 | Auth fields: 8987(ACCT_TYPE), 9081-9086, 9000, 9085 |
| 10301034 → 12009553 | 证券市值额度查询 | 1 | 448→60236(证券账户) |
| 10302001 → 12009200 | 普通委托透传 | 11 | 448→60236, 625→60180(dict), 48→60006, 38→60149, 44→60026, 9107→60025, 8902→60004, 8842→60206/54(dict), 40→40/59(dict) |
| 10302010 → 12009501 | 最大可交易数量计算 | 10 | Similar to 12009200 + 9082→9082(HIQTY_FLAG) |
| 10303001 → 12009550 | 可用资金查询 | 3 | 8902→60004, 15→15(dict), 9080→9080 |
| 10303002 → 12009551 | 可用股份查询 | 11 | Stock position + pagination |
| 10303005 → 12009554 | 股东账户查询 | 8 | Shareholder account + pagination |
| 10303131 → 12009552 | 可用资金查询(集中交易) | 4 | Fund query + BLN_FLAG |
| 10305015 → 12009502 | 资金划拨(集中交易) | 3 | Fund transfer: 15→15, 9081→9081, 8983→8983 |
| 10305019 → 12009503 | 资金划拨(单账户双节点) | 3 | Fund transfer dual-node |
| 10305107 → 12009504 | 股份划拨 | 0 | ⚠️ "待完善" — no field mappings |
| 10309005 → 12009555 | 查询资金划拨流水 | 10 | Transfer history + pagination |
| 10321001 → 12009556 | 标的券信息查询 | 8 | Underlying + pagination |
| 10321004 → 12009557 | 融资融券协议查询 | 4 | Margin agreement |
| 10321010 → 12009558 | 特殊担保证券信息查询 | 6 | Special collateral |
| 10322001 → 12009559 | 融资融券直接还款 | 10 | Repayment fields |
| 10323001 → 12009560 | 融资融券合约查询 | 15 | Contract query + pagination |
| 10323006 → 12009561 | 信用客户资产负债查询 | 1 | 15→15(currency) |
| 10323009 → 12009562 | 股份头寸查询 | 8 | Position + pagination |
| 10323074 → 12009563 | 融资融券资金和信用额度查询 | 1 | 15→15(currency) |

## Business Test for Pass-Through

Use generic `业务接口调用` keyword (no interface-specific keyword needed):

```robot
${biz}=    Get All Base Params    12009500
${ret}=    业务接口调用    12009500    ${biz}
${msgcode}=    Get From Dictionary    ${ret}    msgcode
```

No KW_MAP required — `业务接口调用` takes func_id as first arg.
