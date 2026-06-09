# KCOS→SES 转发测试用例生成模式

## 场景

从 Excel 映射表（`【中金财富】新策略平台接口转换_yyyymmdd.xlsx`）提取 KCOS→KSMP 字段映射关系，为每个映射字段生成 Robot Framework 转发测试用例。

## 核心逻辑

**目的**：验证当 KCOS 旧字段（映射到 SES 新接口必填字段）被删除时，SES 新接口返回 `-243003`（必填字段缺失）。

**测试断言**（⚠️ 关键）：
```robot
Remove From Dictionary    ${params}    ${old_fix}    # 删除旧字段
Should Be Equal As Integers    ${msg_code}    -243003    # 期望返回必填缺失错误
Should Contain    ${msg_text}    ${新接口字段中文名}    # 错误信息含新接口字段中文名
```

> ⚠️ **Pitfall**: SES API 返回中文字段名（如 `功能入参[查询方向]不能为空`），**不是**英文名（如 `query_flag`）。断言必须使用 XML 中的**字段中文名**，不能用 Excel 里的英文列代码。英文名只用于测试用例命名和 Remove From Dictionary。
>
> 2026-05-26 确认：用户运行测试时发现 `Should Contain ${msg_text} query_flag` 失败，因为返回的是 `功能入参[查询方向]不能为空`。正确的断言是 `Should Contain ${msg_text} 查询方向`。

## Excel 结构分析

### 普通单委托/条件单委托 Sheet（列结构）
| 列索引 | 内容 |
|--------|------|
| col[0] | 老平台字段名 |
| col[1] | 老平台列代码 |
| col[2] | 类型 |
| col[3] | 必输 |
| col[4] | FIX域 |
| col[6] | 新平台字段名 |
| col[7] | 新平台列代码 |
| col[8] | 类型 |
| col[9] | 必输（新接口） |
| col[10] | FIX域（新接口） |
| col[11] | 映射类型 |
| col[12] | 转换规则 |

### 启停接口 Sheet（列结构不同）
| 列索引 | 内容 |
|--------|------|
| col[0] | 老平台字段名 |
| col[4] | 老FIX域 |
| col[7] | 新平台字段名 |
| col[10] | 必输（新接口） |
| col[11] | FIX域（新接口） |

**注意**：启停接口总列数=15，其他sheet总列数=13。解析代码需根据列数判断使用哪套列索引。

## Python 生成代码

```python
import pandas as pd
import re
import os

EXCEL_PATH = r"E:\金证上海总部\中金财富新策略执行平台\【中金财富】新策略平台接口转换_20260525_fixed.xlsx"
XML_PATH = r"E:\金证上海总部\malbmtest\MaCliApiTest\KS4_SES_策略业务接口.xml"
ROBOT_DIR = r"E:\金证上海总部\中金财富新策略执行平台\KSMP_SES_接口测试\robot_tests_win"

def get_xml_required_fields(func_id):
    """从 KS4_SES_策略业务接口.xml 获取接口必填字段（FIX ID -> 中文名）"""
    import xml.etree.ElementTree as ET
    tree = ET.parse(XML_PATH)
    root = tree.getroot()
    required = {}
    for lbm in root.findall('.//lbm'):
        if lbm.get('funcid') == func_id:
            for inp in lbm.findall('in'):
                fix_id = inp.get('fix', '')
                name = inp.get('name', '')
                req = inp.get('required', 'N')
                if req in ['√', 'Y']:
                    cn_name = name.split('_')[0] if '_' in name else name
                    required[fix_id] = cn_name
    return required

def parse_sheet(df, sheet_name):
    """解析sheet，提取映射关系"""
    num_cols = len(df.columns)
    # 启停接口列结构不同
    if num_cols == 15:
        new_fix_col, old_fix_col = 11, 4
        old_cn_col, old_code_col = 0, 1
        new_cn_col, new_code_col = 7, 8
    else:
        new_fix_col, old_fix_col = 10, 4
        old_cn_col, old_code_col = 0, 1
        new_cn_col, new_code_col = 6, 7

    mappings = []
    for idx in range(4, len(df)):
        row = df.iloc[idx]
        old_cn = row[old_cn_col]
        old_code = row[old_code_col]
        old_fix_raw = row[old_fix_col]
        new_cn = row[new_cn_col]
        new_code = row[new_code_col]
        new_fix_raw = row[new_fix_col]

        if pd.isna(old_cn) and pd.isna(new_cn):
            continue
        if str(old_cn) == '老平台字段名':
            continue

        old_fix_str = ''
        new_fix_str = ''
        try:
            if pd.notna(old_fix_raw) and str(old_fix_raw).replace('.', '').isdigit():
                old_fix_str = str(int(float(old_fix_raw)))
        except:
            pass
        try:
            if pd.notna(new_fix_raw) and str(new_fix_raw).replace('.', '').isdigit():
                new_fix_str = str(int(float(new_fix_raw)))
        except:
            pass

        mappings.append({
            'old_cn': str(old_cn) if pd.notna(old_cn) else '',
            'old_code': str(old_code) if pd.notna(old_code) else '',
            'old_fix': old_fix_str,
            'new_cn': str(new_cn) if pd.notna(new_cn) else '',
            'new_code': str(new_code) if pd.notna(new_code) else '',
            'new_fix': new_fix_str
        })
    return mappings

def generate_robot_file(sheet_name, old_func, new_func, output_dir):
    """生成单个转发测试用例文件"""
    df = pd.read_excel(EXCEL_PATH, sheet_name=sheet_name, header=None)
    mappings = parse_sheet(df, sheet_name)

    # 按新接口XML必填字段过滤
    xml_required = get_xml_required_fields(new_func)
    test_cases = []
    for m in mappings:
        if m['new_fix'] in xml_required:
            test_cases.append({
                'old_cn': m['old_cn'],
                'old_fix': m['old_fix'],
                'new_cn': xml_required[m['new_fix']],  # 使用XML中的中文名
                'new_fix': m['new_fix']
            })

    # 生成robot文件...
```

## 转发测试用例 vs SES 原生测试用例

| 特征 | SES 原生测试 | KCOS→SES 转发测试 |
|------|-------------|------------------|
| 测试目的 | 验证 SES 接口字段必填校验 | 验证 KCOS→SES 字段映射+转发 |
| 操作 | `Set To Dictionary` 设值 | `Remove From Dictionary` 删除 |
| 断言 | `msgcode != 2101` | `msgcode == -243003` + `msgtext` 含**新字段中文名** |
| 数据源 | KS4_SES_策略业务接口.xml | Excel 映射表 + KS4 XML |

## 已知 Excel 损坏处理

Excel 文件 `【中金财富】新策略平台接口转换_yyyymmdd.xlsx` 使用 openpyxl 读取时会报 `TypeError: expected <class 'openpyxl.styles.fills.Fill'>`，需要先用 zipfile 修复 styles.xml：

```python
import zipfile, re, shutil

def fix_xlsx_styles(src, dst=None):
    if dst is None:
        dst = src.replace('.xlsx', '_fixed.xlsx')
    with zipfile.ZipFile(src, 'r') as zin:
        styles = zin.read("xl/styles.xml").decode('utf-8')
    fixed_fills = '<fills count="2"><fill><patternFill patternType="none"/></fill><fill><patternFill patternType="gray125"/></fill></fills>'
    styles_fixed = re.sub(r'<fills count="\d+">.*?</fills>', fixed_fills, styles, flags=re.DOTALL)
    with zipfile.ZipFile(src, 'r') as zin:
        with zipfile.ZipFile(dst, 'w', zipfile.ZIP_DEFLATED) as zout:
            for item in zin.namelist():
                if item == "xl/styles.xml":
                    zout.writestr(item, styles_fixed.encode('utf-8'))
                else:
                    zout.writestr(item, zin.read(item))
    return dst
```

## Tab 缩进验证

Robot 文件必须使用 **1 个 Tab 字符**缩进（不是4个空格）。验证方法：
```python
with open('test.robot', 'rb') as f:
    first_line = f.readline()
    assert first_line[:1] == b'\t', "Keyword body must use TAB, not spaces"
```
