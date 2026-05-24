# RF Test Case Generator from Excel Mapping Tables

## Context

When generating Robot Framework test case files from Excel interface mapping tables (e.g., KCOS→SES adapter XML verification), the following pattern emerged.

## Pattern

### Input: Excel mapping table with columns
| 老平台字段名 | 老平台列代码 | 类型 | 必输 | FIX域 | 新平台字段名 | 新平台列代码 | 类型 | 必输 | FIX域 | 映射类型 | 转换规则 |

### Output: `.robot` file with `必填字段缺失` + `非必填字段不传/传空值` test cases.

### Code Pattern (Python)

```python
import zipfile
import xml.etree.ElementTree as ET

def read_excel_sheets(excel_path):
    with zipfile.ZipFile(excel_path, 'r') as z:
        # shared strings
        with z.open('xl/sharedStrings.xml') as f:
            ss_tree = ET.parse(f)
        ns_ss = {'ns': 'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}
        shared_strings = []
        for si in ss_tree.findall('.//ns:si', ns_ss):
            texts = [t.text or '' for t in si.findall('.//ns:t', ns_ss)]
            shared_strings.append(''.join(texts))
        
        # sheets
        all_sheets = {}
        for i in range(1, 9):
            with z.open(f'xl/worksheets/sheet{i}.xml') as f:
                tree = ET.parse(f)
            ns = {'ns': 'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}
            rows_data = []
            for row in tree.findall('.//ns:row', ns):
                row_cells = {}
                for cell in row.findall('ns:c', ns):
                    ref = cell.get('r')
                    t = cell.get('t', '')
                    v_elem = cell.find('ns:v', ns)
                    if v_elem is not None and v_elem.text is not None:
                        row_cells[ref] = shared_strings[int(v_elem.text)] if t == 's' else v_elem.text
                rows_data.append(row_cells)
            all_sheets[i] = rows_data
    return all_sheets

def get_cell(row_cells, col, row_1indexed):
    return row_cells.get(f'{col}{row_1indexed}', '')

def extract_ses_fields(sheet_idx, all_sheets):
    """Extract {fix_id: {code, name, type, req}} from SES-side columns (G,H,I,J,K)."""
    rows = all_sheets[sheet_idx]
    fields = {}
    for row_idx in range(4, len(rows)):  # data starts at row 5 (0-indexed=4)
        row = rows[row_idx]
        excel_row = row_idx + 1
        new_code = get_cell(row, 'H', excel_row)
        new_name = get_cell(row, 'G', excel_row)
        new_type = get_cell(row, 'I', excel_row)
        new_req  = get_cell(row, 'J', excel_row)
        new_fix  = get_cell(row, 'K', excel_row)
        if new_fix and new_fix != '—' and str(new_fix).strip().lstrip('-').isdigit():
            fix_id = int(str(new_fix).strip())
            if fix_id not in fields:
                fields[fix_id] = {
                    'fix_id': fix_id,
                    'code': str(new_code).strip(),
                    'name': str(new_name).strip(),
                    'type': str(new_type).strip(),
                    'req': 'Y' if new_req in ('Y', '√') else 'N'
                }
    return fields

def generate_robot_test(func_id, func_name, req_fields, opt_fields):
    """Generate .robot file content. Uses TAB (not spaces) for keyword body indentation."""
    lines = [
        "*** Settings ***",
        "Library    Collections",
        "Library    MaCliApiTest",
        "Resource    common.robot",
        "",
        "*** Test Cases ***",
        "",
        f"{func_id}_ALL_必填字段缺失",
        "\t[Documentation]    全部字段缺失 -> -243003",
        f"\t全部字段缺失    {func_id}",
        "",
    ]
    for fix_id in sorted(req_fields.keys()):
        f = req_fields[fix_id]
        lines += [
            f"{func_id}_{fix_id}_{f['code']}_{f['name']}_缺失_必填",
            f"\t[Documentation]    【必填】{f['name']} 缺失 -> -243003",
            f"\t必填字段缺失    {func_id}    {f['code']}",
            "",
        ]
    for fix_id in sorted(opt_fields.keys()):
        f = opt_fields[fix_id]
        lines += [
            f"{func_id}_{fix_id}_{f['code']}_{f['name']}_不传_非必填",
            f"\t[Documentation]    【非必填】{f['name']} 不传",
            f"\t非必填字段不传    {func_id}    {f['code']}",
            "",
            f"{func_id}_{fix_id}_{f['code']}_{f['name']}_传空值_非必填",
            f"\t[Documentation]    【非必填】{f['name']} 传空值",
            f"\t非必填字段传空值    {func_id}    {f['code']}",
            "",
        ]
    return '\n'.join(lines)
```

### Key conventions
- **Indent**: 1 TAB character for keyword bodies (not 4 spaces). Verified by: `line[:1] == b'\t'`
- **Naming**: `{func_id}_{fix_id}_{field_code}_{cn_name}_{status}_{req_flag}`
- **Required fields**: generate `缺失_必填` test case only
- **Optional fields**: generate both `不传_非必填` and `传空值_非必填` test cases
- **Common keywords used**: `全部字段缺失`, `必填字段缺失`, `非必填字段不传`, `非必填字段传空值` (defined in `common.robot`)
