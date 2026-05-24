# Extracting Interface Field Definitions from docx (KS4_SES_策略业务接口.docx)

## Context

When `base_params.yaml` (Linux data source) is not available on Windows, field definitions must be extracted directly from the interface specification docx.

## Verified Func-ID → Table Index Mapping (May 2026)

The docx contains ~65 tables. Table index does NOT equal func_id. Func-ID appears in **paragraph text** (not table cells), and tables follow sequentially in body order.

**Confirmed mapping** (traverse body children to pair paragraph func_id with subsequent table):

```
func_id_to_table_idx = {
    '12000001': 1,    # 30 fields
    '12000003': 3,    # 7 fields
    '12000019': 10,   # 6 fields
    '12000030': 25,   # 28 fields
    '12000998': 19,   # 7 fields
    '12001001': 33,   # 13 fields
    '12001003': 36,   # 9 fields
    '12002003': 46,   # 12 fields
    '12002005': 49,   # 15 fields
    '12008001': 55,   # 42 fields
    '12008002': 58,   # 14 fields
    '12008003': 63,   # 19 fields
}
```

Finding the mapping programmatically:

```python
from docx import Document

doc = Document(r"E:\金证上海总部\中金财富新策略执行平台\KS4_SES_策略业务接口.docx")

# Tables are in doc.tables[]; func_ids are in paragraphs.
# Traverse body._element.body_children to find paragraphs containing func_id,
# then the next table encountered belongs to that func_id.
# Simpler: find func_id in doc.paragraphs, note index, tables follow in sequence.
```

## Actual Docx Table Column Structure (May 2026 confirmed)

**Header row (rows[0])**: `列名(CN) | 列代码(EN) | 列类型 | 必输(X/√) | FIX域 | Qstep_tag/说明`

| Cell Index | Content |
|------------|---------|
| cells[0] | Chinese field name (display label) |
| cells[1] | English field code (**this is the authoritative field name**) |
| cells[3] | Required marker: `X` = required, `√` = optional, empty = optional |
| cells[4] | FIX domain ID — **may span multiple cells** if IDs are split, always `.join()` |

```python
def extract_docx_fields(table):
    """Extract (field_cn, field_en, required, fix_id) from a docx table."""
    rows = table.rows
    fields = []
    for row in rows[1:]:  # skip header
        cells = [c.text.strip() for c in row.cells]
        field_cn = cells[0]
        field_en = cells[1]
        required = 'X' in cells[3] if len(cells) > 3 else False
        # FIX ID may be split across cells — always join cells[4:]
        fix_text = ''.join(cells[4:]).strip()
        fix_id = fix_text if fix_text else None
        if field_en:
            fields.append((field_cn, field_en, required, fix_id))
    return fields
```

## Converting FIX IDs to English (field_maps.yaml)

English names come directly from docx `cells[1]` — no mapping needed for the forward direction. `field_maps.yaml` is only needed for the **reverse** direction (FIX ID → English name) when building `获取字段中文名`:

```python
import yaml

with open(r"E:\金证上海总部\中金财富新策略执行平台\KSMP_SES_接口测试\robot_tests\data\field_maps.yaml", "r") as f:
    field_maps = yaml.safe_load(f)

# field_maps[func_id_str] = {str(fix_id): field_en}
# e.g. field_maps["12000001"]["60000"] = "cl_strategy_no"
eng_map = field_maps.get(func_id_str, {})
english_name = eng_map.get(str(fix_id), field_en)  # fallback to docx English name
```

## Complete FIX ID Reference (May 2026 confirmed)

| FIX ID | English Name | Notes |
|--------|-------------|-------|
| 60000 | cl_strategy_no | |
| 60001 | strategy_no | |
| 60004 | cust_id | |
| 60005 | trade_market | |
| 60006 | trade_code | |
| 60007 | sub_sys_sn | |
| 60031 | client_remark | |
| 60134 | strategy_code | |
| 60148 | bgn_date | |
| 60010 | end_date | |
| 10025 | cash_acct | |
| 60173 | cash_acct_type | |
| 37 | order_id | |
| 75 | trade_date | |
| 54 | side | |
| 77 | position_effect | |
| 59 | time_in_force | |
| 60105 | query_account | |
| 60106 | query_flag | |
| 60107 | query_pos | |
| 60108 | query_num | |
| 60111 | expiration_time | |
| 60219 | cl_ord_id | |
| 60220 | order_flag / supplement_ord_rpt_type | context-dependent |
| 60236 | security_acct | |
| 60170 | strategy_bsn | |
| 60180 | trade_board | |
| 60178 | trade_biz | |
| 60177 | trade_biz_action | |
| 60149 | order_qty | |
| 60026 | order_price | |
| 60154 | trig_price | |
| 60193 | cli_reference_1 | |
| 60194 | cli_reference_2 | |
| 60195 | cli_reference_3 | |
| 60196 | cli_reference_4 | |
| 60197 | cli_reference_5 | |
| 60198 | cli_reference_5 | |
| 60142 | reference | |
| 60206 | order_prop | |
| 60205 | ext_ord_id | |
| 60141 | exe_info | |
| 60032 | ret_info | |
| 10008 | ret_code | |
| 60027 | order_status | |
| 10059 | occur_date | |
| 10060 | occur_time | |
| 60117 | oldest_stra_order_sn | |
| 60033 | raw_order_sn | |
| 60025 | stra_order_sn | |
| 60103 | run_mode | |
| 60246 | trd_biz_type | |
| 60165 | strategy_type | |
| 60163 | strategy_param | |
| 60140 | init_strategy_status | |
| 60181 | cl_strategy_name | |
| 60147 | end_time | |
| 60009 | beg_time | |
| 10112 | source_id | |
| 10196 | instruction_id | |
| 10121 | force_only_rth | |
| 432 | expire_date | |
| 126 | expire_time | |
| 10217 | bcan_north_id | |
| 10202 | trade_unit_id | |
| 61089 | commission | |
| 60247 | operation_content | |

## Building Get Base Params Keywords

```python
keyword_lines = []
keyword_lines.append(f"Get Base Params {func_id}")
keyword_lines.append(f"\t[Arguments]\t${{params}}")
for field_cn, field_en, required, fix_id in fields:
    keyword_lines.append(f'\tSet To Dictionary\t${{params}}\t{field_en}\t${{EMPTY}}')
```

## CRITICAL: Execute_code write_file Truncates Large Files

`execute_code` `write_file()` silently truncates content at ~5000 bytes. For `common.robot` (typically 40000+ chars), **always use Python direct I/O**:

```python
with open(path, 'w', encoding='utf-8', newline='\n') as f:
    f.write(content)  # single write call, no truncation
```

Verify after write: re-read as bytes and confirm `len(content.encode('utf-8'))` matches intended size.

## Limitations

- Response fields (响应参数) are NOT needed for `Get Base Params` — only request fields
- FIX IDs may span multiple cells — always `.join()` cells[4:]
- Default values set to `${EMPTY}` — adjust based on business context
