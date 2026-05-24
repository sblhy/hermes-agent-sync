# KCOS↔SES 适配器接口映射表解析

## 概述

本文档描述如何正确解析《【中金财富】新策略平台接口转换.xlsx》中的字段映射表，用于生成KCOS→SES适配器转发测试用例。

**与标准KCOS/SES接口文档的区别**：
- 标准接口文档：单接口、单向映射（KCOS请求→KCOS响应 或 SES请求→SES响应）
- 适配器映射表：双向映射（KCOS请求→SES请求 + SES响应→KCOS响应）

---

## Excel 文件结构

### Sheet 命名规则

| Sheet编号 | 内容 | KCOS功能号 | SES功能号 |
|-----------|------|-----------|-----------|
| 1 | 条件单委托 | 10388101 | 12000001 |
| 2 | 普通单委托 | 10388101 | 12000020 |
| 3 | 普通单撤单 | 10388102 | 12000021 |
| 4 | 策略启停 | 10388120 | 12000007 |
| 5 | 委托查询 | 10388301 | 12001003 |
| 6 | 委托查询(SES侧) | 10388301 | 12001003 |
| 7 | 成交查询 | 10388312 | 12001005 |
| 8 | 子委托查询 | 10388315 | 12001004 |

### 每个 Sheet 的布局

```
Row 1:  老平台功能号：10388101          |  新平台功能号：12000001
Row 3:  ==== 入参映射 ====
Row 4:  老平台字段名 | 老平台列代码 | 类型 | 必填 | FIX域 | 规则 | 新平台字段名 | 新平台列代码 | 类型 | 必填 | FIX域
Row 5-81:  入参数据行...
Row 83: ==== 出参映射 ====
Row 84:  新平台字段名 | 新平台列代码 | 类型 | FIX域 |      |      | 老平台字段名 | 老平台列代码 | 类型 | FIX域 | 转换规则
Row 85-117:  出参数据行...
```

---

## 列布局详解

### 入参映射 section（Row 3-81）

| Excel列 | A | B | C | D | E | F | G | H | I | J | K |
|---------|---|---|---|---|---|---|---|---|---|---|---|
| KCOS字段 | 字段名 | 列代码 | 类型 | 必填 | FIX域 | 规则 | — | — | — | — | — |
| SES字段 | — | — | — | — | — | — | 字段名 | 列代码 | 类型 | 必填 | FIX域 |

### 出参映射 section（Row 83+）

| Excel列 | A | B | E | F | G | H | K |
|---------|---|---|---|---|---|---|---|
| SES字段 | 字段名 | 列代码 | FIX域 | — | — | — | — |
| KCOS字段 | — | — | — | — | 字段名 | 列代码 | 转换规则 |

**注意**：出参映射的列布局与入参映射不同！
- SES字段：列A(名称)、列B(代码)、列E(FIX域)
- KCOS字段：列G(名称)、列H(代码)、列K(转换规则)

---

## Python 解析代码

### 完整解析函数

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
                pass
        return all_sheets_data

def get_cell(row_cells, col, row_num_1indexed):
    """按Excel列名+行号获取单元格值（1-indexed）"""
    return row_cells.get(f'{col}{row_num_1indexed}', '')

def parse_sheet_complete(sheet_data):
    """
    完整解析sheet:
    - 入参映射: KCOS请求 → SES请求
    - 出参映射: SES响应 → KCOS响应(含转换规则)
    
    返回: (in_mappings, out_mappings)
    """
    in_mappings = []   # KCOS→SES 入参
    out_mappings = []  # SES→KCOS 出参
    
    section = 'header'
    for row_idx in range(len(sheet_data)):
        row = sheet_data[row_idx]
        excel_row = row_idx + 1
        
        a = get_cell(row, 'A', excel_row)
        
        # 检测section切换
        if '==== 入参映射 ====' in str(a):
            section = 'in'
            continue
        if '==== 出参映射 ====' in str(a):
            section = 'out'
            continue
        
        if section == 'in':
            # 入参映射: A-E=KCOS字段, G-K=SES字段
            old_name = get_cell(row, 'A', excel_row)
            old_code = get_cell(row, 'B', excel_row)
            old_type = get_cell(row, 'C', excel_row)
            old_req = get_cell(row, 'D', excel_row)
            old_fix = get_cell(row, 'E', excel_row)
            new_name = get_cell(row, 'G', excel_row)
            new_code = get_cell(row, 'H', excel_row)
            new_type = get_cell(row, 'I', excel_row)
            new_req = get_cell(row, 'J', excel_row)
            new_fix = get_cell(row, 'K', excel_row)
            
            if old_name and old_name not in ('老平台字段名', '—') and old_code and old_code not in ('老平台列代码', '—'):
                if old_fix and str(old_fix).strip().lstrip('-').isdigit():
                    in_mappings.append({
                        'old_fix': int(str(old_fix).strip()),
                        'old_code': str(old_code).strip(),
                        'old_name': str(old_name).strip(),
                        'old_type': str(old_type).strip() if old_type and old_type != '—' else '',
                        'old_req': 'Y' if str(old_req).strip() in ('Y', '√') else 'N',
                        'new_fix': int(str(new_fix).strip()) if new_fix and new_fix != '—' and str(new_fix).strip().lstrip('-').isdigit() else None,
                        'new_code': str(new_code).strip() if new_code and new_code != '—' else '',
                        'new_name': str(new_name).strip() if new_name and new_name != '—' else '',
                        'new_type': str(new_type).strip() if new_type and new_type != '—' else '',
                        'new_req': 'Y' if str(new_req).strip() in ('Y', '√') else 'N',
                    })
        
        elif section == 'out':
            # 出参映射: A=SES名称, B=SES代码, E=SES_FIX, G=KCOS名称, H=KCOS代码, K=转换规则
            ses_name = get_cell(row, 'A', excel_row)
            ses_code = get_cell(row, 'B', excel_row)
            ses_fix = get_cell(row, 'E', excel_row)
            rule = get_cell(row, 'K', excel_row)
            kcos_name = get_cell(row, 'G', excel_row)
            kcos_code = get_cell(row, 'H', excel_row)
            
            if ses_code and ses_code not in ('新平台列代码', '—'):
                out_mappings.append({
                    'ses_name': str(ses_name).strip() if ses_name and ses_name != '—' else '',
                    'ses_code': str(ses_code).strip() if ses_code and ses_code != '—' else '',
                    'ses_fix': int(str(ses_fix).strip()) if ses_fix and ses_fix != '—' and str(ses_fix).strip().lstrip('-').isdigit() else None,
                    'rule': str(rule).strip() if rule else '',
                    'kcos_name': str(kcos_name).strip() if kcos_name and kcos_name != '—' else '',
                    'kcos_code': str(kcos_code).strip() if kcos_code and kcos_code != '—' else '',
                })
    
    return in_mappings, out_mappings
```

---

## 测试用例生成模式

### 适配器转发测试用例结构

每个接口需要生成以下类型的测试用例：

| 测试类型 | 说明 | 优先级 |
|---------|------|--------|
| 全部必填字段入参测试 | 验证所有必填字段正确映射 | P0 |
| 逐个必填字段缺失测试 | 验证必填字段缺失时返回错误 | P1 |
| 逐个字段映射正确性测试 | 验证每个字段值正确转换 | P1 |
| 无映射字段处理测试 | 验证KCOS有但SES无的字段被正确过滤 | P2 |
| SES出参映射测试 | 验证SES响应正确映射回KCOS | P0 |
| 字典转换测试 | 验证"根据状态字典规则转换"等规则 | P1 |
| 分支路由测试 | 验证10388101按ATTR_CODE路由到不同SES接口 | P0 |

### 分支路由特殊逻辑

`10388101` 接口根据 `ATTR_CODE(9101)` 字段值路由到不同的SES接口：
- `ATTR_CODE` = 条件单编码 → `12000001`（条件单委托）
- `ATTR_CODE` = 普通单编码 → `12000020`（普通单委托）

### 字典转换规则类型

| 规则类型 | 说明 | 示例 |
|---------|------|------|
| 直接映射 | 值直接复制 | SES `cl_strategy_no` → KCOS `CLI_ORDER_NO` |
| 根据状态字典规则转换 | 使用字典映射 | SES `strategy_status` → KCOS `EXE_STATUS` |
| 根据字典映射 | 使用字典映射 | SES `strategy_code` → KCOS `ATTR_CODE` |
| 不映射 | SES有但KCOS无此字段 | SES `occur_date` → 不映射 |

---

## 使用示例

```python
# -*- coding: utf-8 -*-
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
import os

excel_path = r"D:\中金财富新策略执行平台\【中金财富】新策略平台接口转换.xlsx"
OUTPUT_DIR = r"D:\中金财富新策略执行平台\KSMP_SES_接口测试"
AUTHOR = "测试工程师"

# 读取Excel
all_sheets = read_excel_mapping(excel_path)

sheet_info = {
    1: ('10388101', '12000001', '条件单委托'),
    2: ('10388101', '12000020', '普通单委托'),
    3: ('10388102', '12000021', '普通单撤单'),
    4: ('10388120', '12000007', '策略启停'),
    5: ('10388301', '12001003', '委托查询'),
    7: ('10388312', '12001005', '成交查询'),
    8: ('10388315', '12001004', '子委托查询'),
}

all_data = {}
for idx, (sheet_idx, (kcos_id, ses_id, name)) in enumerate(sheet_info.items()):
    in_map, out_map = parse_sheet_complete(all_sheets[sheet_idx])
    all_data[idx+1] = {
        'kcos_id': kcos_id, 'ses_id': ses_id, 'name': name,
        'in_mappings': in_map, 'out_mappings': out_map
    }
    print(f"Sheet {idx+1} ({name}): 入参={len(in_map)}, 出参={len(out_map)}")

# 生成测试用例Excel
wb = Workbook()
wb.remove(wb.active)

headers = ["目录层级", "用例名称", "用例类型", "关联需求编号", "作者", "优先级", "步骤名", "前置条件", "执行步骤", "预期结果", "描述"]

for sheet_num, data in all_data.items():
    test_cases = generate_forwarding_test_cases(...)
    ws = wb.create_sheet(title=f"{data['name'][:28]}_{data['kcos_id']}")
    # ... 添加测试用例
    print(f"Generated: {data['name']}_{data['kcos_id']} - {len(test_cases)} cases")

output_path = os.path.join(OUTPUT_DIR, "KCOS_SES_适配器转发测试用例_完整版.xlsx")
wb.save(output_path)
print(f"Total: {total} test cases, saved to {output_path}")
```

---

## 已知 Sheet 字段数量

| Sheet | 接口 | 入参数 | 出参数 |
|-------|------|--------|--------|
| 1 | 条件单委托 10388101→12000001 | 67 | 23 |
| 2 | 普通单委托 10388101→12000020 | 67 | 27 |
| 3 | 普通单撤单 10388102→12000021 | 20 | 18 |
| 4 | 策略启停 10388120→12000007 | 7 | 5 |
| 5 | 委托查询 10388301→12001003 | 21 | 57 |
| 7 | 成交查询 10388312→12001005 | 13 | 65 |
| 8 | 子委托查询 10388315→12001004 | 16 | 55 |

**注意**：Sheet 6 是委托查询的重复(SES侧视角)，与 Sheet 5 内容相同。
