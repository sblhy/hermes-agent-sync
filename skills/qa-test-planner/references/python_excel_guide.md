# Python Excel 处理指南

## 概述

本指南提供使用 Python 处理 Excel 文件的最佳实践，适用于测试用例生成、需求文档读取等场景。

---

## 安装依赖

```bash
pip install openpyxl pandas
```

- `openpyxl`: Excel 读写（.xlsx 格式）
- `pandas`: 数据分析，提供更便捷的表格操作

---

## 读取 Excel 文件

### 基础读取

```python
# -*- coding: utf-8 -*-
from openpyxl import load_workbook

wb = load_workbook('input.xlsx')
ws = wb.active  # 或 wb['Sheet1']
value = ws['A1'].value
for row in ws.iter_rows(min_row=1, max_row=10, values_only=True):
    print(row)
```

### 中文路径

```python
input_path = r"E:\项目\需求文档2026.xlsx"
wb = load_workbook(input_path)
```

---

## 生成 Excel 文件

### 基础生成

```python
# -*- coding: utf-8 -*-
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment

wb = Workbook()
ws = wb.active
ws.title = "测试用例"

headers = ["目录层级", "用例名称", "用例类型", "关联需求编号", "作者", "优先级"]
for col, header in enumerate(headers, 1):
    cell = ws.cell(row=1, column=col, value=header)
    cell.font = Font(bold=True)
    cell.fill = PatternFill(start_color="F5DEB3", end_color="F5DEB3", fill_type="solid")

for row_idx, tc in enumerate(test_cases, 2):
    for col_idx, key in enumerate(headers, 1):
        ws.cell(row=row_idx, column=col_idx, value=tc[key])

wb.save(output_path)
```

---

## KCOS/SES 接口映射表读取（zipfile + xml.etree）

适用于直接读取 .xlsx 的 sharedStrings.xml 和 sheet XML，无需 openpyxl 逐行读取。**Windows 路径直接传给 zipfile**。

### 读取 Excel 映射表（8个Sheet）

```python
# -*- coding: utf-8 -*-
import zipfile
import xml.etree.ElementTree as ET

def read_excel_mapping(excel_path):
    """读取Excel映射表（sharedStrings + sheet XML）"""
    with zipfile.ZipFile(excel_path, 'r') as z:
        # 1. 读取 sharedStrings
        with z.open('xl/sharedStrings.xml') as f:
            ss_tree = ET.parse(f)
        ns_ss = {'ns': 'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}
        shared_strings = []
        for si in ss_tree.findall('.//ns:si', ns_ss):
            texts = [t.text or '' for t in si.findall('.//ns:t', ns_ss)]
            shared_strings.append(''.join(texts))

        # 2. 读取每个sheet
        all_sheets_data = {}
        for i in range(1, 9):
            sheet_file = f'xl/worksheets/sheet{i}.xml'
            try:
                with z.open(sheet_file) as f:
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
                            if t == 's':
                                row_cells[ref] = shared_strings[int(v_elem.text)]
                            else:
                                row_cells[ref] = v_elem.text
                    rows_data.append(row_cells)
                all_sheets_data[i] = rows_data
            except Exception as e:
                pass  # sheet不存在则跳过
        return all_sheets_data

def get_cell_val(row_cells, col, row_num_1indexed):
    """按Excel列名+行号获取单元格值（1-indexed）"""
    return row_cells.get(f'{col}{row_num_1indexed}', '')

def extract_fields_from_sheet(rows_data, sheet_idx, side='kcos'):
    """
    从sheet提取字段映射
    side='kcos': KCOS老字段从 B(代码)/A(名称)/C(类型)/D(必填)/E(FIX_ID) 列
    side='ses':  SES新字段从 H(代码)/G(名称)/I(类型)/J(必填)/K(FIX_ID) 列
    """
    rows = rows_data[sheet_idx]
    fields = {}
    for row_idx in range(4, len(rows)):  # 从第4行开始（0-indexed=第5行）
        row = rows[row_idx]
        excel_row = row_idx + 1  # Excel行号从1开始

        if side == 'kcos':
            old_code = get_cell_val(row, 'B', excel_row)
            old_name = get_cell_val(row, 'A', excel_row)
            old_type = get_cell_val(row, 'C', excel_row)
            old_req  = get_cell_val(row, 'D', excel_row)
            old_fix  = get_cell_val(row, 'E', excel_row)
        else:
            new_code = get_cell_val(row, 'H', excel_row)
            new_name = get_cell_val(row, 'G', excel_row)
            new_type = get_cell_val(row, 'I', excel_row)
            new_req  = get_cell_val(row, 'J', excel_row)
            new_fix  = get_cell_val(row, 'K', excel_row)

        fix_id_col = old_fix if side == 'kcos' else new_fix
        if fix_id_col and fix_id_col != '—':
            try:
                fix_id = int(str(fix_id_col).strip())
            except ValueError:
                continue
            if fix_id not in fields:
                req_val = old_req if side == 'kcos' else new_req
                req_mark = 'Y' if str(req_val).strip() in ('Y', '√') else 'N'
                fields[fix_id] = {
                    'fix_id': fix_id,
                    'code': str(old_code if side == 'kcos' else new_code).strip(),
                    'name': str(old_name if side == 'kcos' else new_name).strip(),
                    'type': str(old_type if side == 'kcos' else new_type).strip(),
                    'req': req_mark
                }
    return fields
```

### Excel 列布局（接口转换.xlsx）

| 列 | A | B | C | D | E | … | G | H | I | J | K |
|----|---|---|---|---|---|---|---|---|---|---|---|
| KCOS字段 | 字段名称 | 字段代码 | 类型 | 必填 | FIX_ID | … | SES名称 | SES代码 | 类型 | 必填 | FIX_ID |

读取时跳过前4行（表头），从第5行开始解析数据。

### 生成 KCOS 格式测试用例 Excel

```python
# -*- coding: utf-8 -*-
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment

AUTHOR = "测试工程师"

def format_numbered(items):
    if not items:
        return ""
    if isinstance(items, str):
        return items
    return "\n".join([f"{i+1}. {item}" for i, item in enumerate(items)])

def create_kcos_workbook():
    wb = Workbook()
    ws = wb.active
    ws.title = "KCOS测试用例"
    headers = ["目录层级","用例名称","用例类型","关联需求编号",
               "作者","优先级","步骤名","前置条件","执行步骤","预期结果","描述"]
    column_widths = {'A':35,'B':50,'C':15,'D':18,'E':12,'F':10,'G':10,'H':45,'I':65,'J':55,'K':30}
    for col, width in column_widths.items():
        ws.column_dimensions[col].width = width
    for col, header in enumerate(headers, 1):
        cell = ws.cell(row=1, column=col, value=header)
        cell.font = Font(bold=True, name='微软雅黑', size=11)
        cell.fill = PatternFill(start_color="F5DEB3", end_color="F5DEB3", fill_type="solid")
        cell.alignment = Alignment(horizontal='center', vertical='center', wrap_text=True)
    ws.row_dimensions[1].height = 30
    return wb, ws

def add_test_case(ws, row, tc_data):
    for col_idx, key in enumerate(tc_data.keys(), 1):
        cell = ws.cell(row=row, column=col_idx, value=tc_data[key])
        cell.alignment = Alignment(wrap_text=True, vertical='top')
        cell.font = Font(name='微软雅黑', size=10)

def generate_test_cases(interface_name, func_id, fields, module_path):
    """生成KCOS接口测试用例（必填缺失 + 非必填不传）"""
    test_cases = []
    req_fields = {k: v for k, v in fields.items() if v['req'] == 'Y'}
    opt_fields = {k: v for k, v in fields.items() if v['req'] == 'N'}

    # ALL必填字段缺失（P0）
    test_cases.append({
        "目录层级": f"KSMP_SES适配器/{module_path}",
        "用例名称": f"验证{interface_name}全部必填字段缺失时返回错误",
        "用例类型": "自动化用例", "关联需求编号": func_id,
        "作者": AUTHOR, "优先级": "P0", "步骤名": "步骤一",
        "前置条件": format_numbered([f"MaCliApiTest测试环境就绪", f"服务器{func_id}接口可用"]),
        "执行步骤": format_numbered([f"调用{func_id}接口不传任何业务字段", f"只传协议固定字段"]),
        "预期结果": format_numbered(["接口返回错误码-243003", "提示必填字段缺失"]),
        "描述": "必填字段缺失测试"
    })

    # 单个必填字段缺失（P1）
    for fix_id in sorted(req_fields.keys()):
        f = req_fields[fix_id]
        test_cases.append({
            "目录层级": f"KSMP_SES适配器/{module_path}",
            "用例名称": f"验证{interface_name}{f['name']}字段缺失时返回错误",
            "用例类型": "自动化用例", "关联需求编号": func_id,
            "作者": AUTHOR, "优先级": "P1", "步骤名": "步骤一",
            "前置条件": format_numbered(["MaCliApiTest测试环境就绪", f"服务器{func_id}接口可用", "准备完整的必填字段数据"]),
            "执行步骤": format_numbered([f"构造{func_id}接口请求参数", f"缺失{f['name']}(FIX_ID:{fix_id})字段", "调用接口"]),
            "预期结果": format_numbered([f"接口返回错误", f"提示{f['name']}字段必填"]),
            "描述": f"FIX_ID:{fix_id} {f['code']} 必填字段缺失测试"
        })

    # 非必填字段不传（P2）
    for fix_id in sorted(opt_fields.keys()):
        f = opt_fields[fix_id]
        test_cases.append({
            "目录层级": f"KSMP_SES适配器/{module_path}",
            "用例名称": f"验证{interface_name}{f['name']}字段不传时正常处理",
            "用例类型": "自动化用例", "关联需求编号": func_id,
            "作者": AUTHOR, "优先级": "P2", "步骤名": "步骤一",
            "前置条件": format_numbered(["MaCliApiTest测试环境就绪", f"服务器{func_id}接口可用", "准备完整的必填字段数据"]),
            "执行步骤": format_numbered([f"构造{func_id}接口请求参数", f"不传{f['name']}(FIX_ID:{fix_id})字段", "调用接口"]),
            "预期结果": format_numbered(["接口正常处理", "使用字段默认值或空值"]),
            "描述": f"FIX_ID:{fix_id} {f['code']} 非必填字段不传测试"
        })
    return test_cases

# 使用示例
# all_sheets = read_excel_mapping(r"D:\中金财富新策略执行平台\【中金财富】新策略平台接口转换.xlsx")
# kcos_fields = extract_fields_from_sheet(all_sheets, 1, 'kcos')
# test_cases = generate_test_cases("10388101_策略委托", "10388101", kcos_fields, "条件单委托")
# wb, ws = create_kcos_workbook()
# for r, tc in enumerate(test_cases, 2):
#     add_test_case(ws, r, tc)
# wb.save(r"D:\输出路径\KCOS_10388101测试用例.xlsx")
```

---

## 完整 KCOS 测试用例生成模板

```python
# -*- coding: utf-8 -*-
"""
KCOS 测试用例生成脚本
用于生成符合金证 KCOS 系统标准的测试用例 Excel
"""

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from datetime import datetime

# ============ 配置区域 ============
OUTPUT_PATH = r"E:\金证上海总部\KCOS测试用例_20260413.xlsx"
AUTHOR = "李海云"
# =================================


def create_kcos_workbook():
    """创建 KCOS 测试用例工作簿"""
    wb = Workbook()
    ws = wb.active
    ws.title = "测试用例"
    
    headers = [
        "目录层级", "用例名称", "用例类型", "关联需求编号", 
        "作者", "优先级", "步骤名", "前置条件", 
        "执行步骤", "预期结果", "描述"
    ]
    
    column_widths = {
        'A': 25, 'B': 50, 'C': 15, 'D': 15, 'E': 10, 'F': 10, 'G': 10,
        'H': 40, 'I': 60, 'J': 50, 'K': 35,
    }
    for col, width in column_widths.items():
        ws.column_dimensions[col].width = width
    
    for col, header in enumerate(headers, 1):
        cell = ws.cell(row=1, column=col, value=header)
        cell.font = Font(bold=True)
        cell.fill = PatternFill(start_color="F5DEB3", end_color="F5DEB3", fill_type="solid")
        cell.alignment = Alignment(horizontal='center', vertical='center')
    
    return wb, ws


def add_test_case(ws, row, tc_data):
    for col_idx, key in enumerate(tc_data.keys(), 1):
        cell = ws.cell(row=row, column=col_idx, value=tc_data[key])
        cell.alignment = Alignment(wrap_text=True, vertical='top')


def format_with_numbering(items):
    if not items:
        return ""
    if isinstance(items, str):
        return items
    return "\n".join([f"{i+1}. {item}" for i, item in enumerate(items)])


def generate_test_cases():
    wb, ws = create_kcos_workbook()
    
    test_cases = [
        {
            "目录层级": "策略商城管理/产品管理/佣金管理",
            "用例名称": "验证编辑产品时佣金字段允许输入小数位后5位",
            "用例类型": "非自动化用例",
            "关联需求编号": "ZQKCOS-7546",
            "作者": AUTHOR,
            "优先级": "P1",
            "步骤名": "步骤一",
            "前置条件": format_with_numbering([
                "已登录系统",
                "具有产品管理权限",
                "进入【策略商城管理】-【产品管理】页面",
                "找到可编辑的产品记录"
            ]),
            "执行步骤": format_with_numbering([
                "点击【编辑】按钮进入产品编辑页面",
                "找到佣金输入框",
                "输入佣金值：0.12345（5位小数）",
                "点击【保存】按钮"
            ]),
            "预期结果": format_with_numbering([
                "佣金字段正常接受5位小数输入",
                "保存成功，无错误提示",
                "页面显示保存成功提示"
            ]),
            "描述": "正向测试"
        },
    ]
    
    for idx, tc in enumerate(test_cases, 2):
        add_test_case(ws, idx, tc)
    
    wb.save(OUTPUT_PATH)
    print(f"测试用例已生成: {OUTPUT_PATH}")
    print(f"总用例数: {len(test_cases)}")


if __name__ == "__main__":
    generate_test_cases()
```

---

## 读取需求文档并生成测试用例

```python
# -*- coding: utf-8 -*-
from openpyxl import load_workbook, Workbook
from openpyxl.styles import Font, PatternFill, Alignment

req_wb = load_workbook(r"E:\需求文档.xlsx")
req_ws = req_wb.active

requirements = []
for row in req_ws.iter_rows(min_row=2, values_only=True):
    if row[0]:
        requirements.append({
            "id": row[0],
            "title": row[3],
            "desc": row[11],
            "author": row[24],
        })

print(f"读取到 {len(requirements)} 条需求")

tc_wb = Workbook()
tc_ws = tc_wb.active
tc_ws.title = "测试用例"

headers = ["目录层级","用例名称","用例类型","关联需求编号","作者","优先级","前置条件","执行步骤","预期结果"]
for col, h in enumerate(headers, 1):
    tc_ws.cell(row=1, column=col, value=h).font = Font(bold=True)

tc_row = 2
for req in requirements:
    tc = {
        "目录层级": "功能模块",
        "用例名称": f"验证{req['title']}功能正常",
        "用例类型": "非自动化用例",
        "关联需求编号": req["id"],
        "作者": req["author"],
        "优先级": "P1",
        "前置条件": "1. 已登录系统",
        "执行步骤": "1. 进入对应功能页面；2. 执行相关操作",
        "预期结果": "功能正常工作",
    }
    for col, val in enumerate(tc.values(), 1):
        tc_ws.cell(row=tc_row, column=col, value=val)
    tc_row += 1

tc_wb.save(r"E:\测试用例.xlsx")
print("测试用例生成完成")
```

---

## 常见问题

### Q: 如何处理 .xls 格式（旧版 Excel）？

```bash
pip install xlrd openpyxl
```

```python
import pandas as pd
df = pd.read_excel('input.xls', engine='xlrd')
df.to_excel('output.xlsx', index=False)
```

### Q: 如何添加下拉列表？

```python
from openpyxl.worksheet.datavalidation import DataValidation

dv = DataValidation(type="list", formula1='"P0,P1,P2,P3"', allow_blank=True)
dv.error = "请选择有效优先级"
dv.errorTitle = "输入错误"
ws.add_data_validation(dv)
dv.add("F2:F100")
```

### Q: 如何设置单元格样式？

```python
from openpyxl.styles import Font, PatternFill, Border, Side, Alignment

cell.font = Font(name='微软雅黑', size=11, bold=True, color='FF0000')
cell.fill = PatternFill(start_color="FFFF00", end_color="FFFF00", fill_type="solid")
thin = Side(style='thin', color='000000')
cell.border = Border(left=thin, right=thin, top=thin, bottom=thin)
cell.alignment = Alignment(horizontal='center', vertical='center', wrap_text=True)
```

---

## 执行脚本

```bash
python generate_test_cases.py
```

---

## 参考资源

- [openpyxl 官方文档](https://openpyxl.readthedocs.io/)
- [pandas Excel 操作](https://pandas.pydata.org/docs/reference/api/pandas.DataFrame.to_excel.html)
