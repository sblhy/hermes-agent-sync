# KCOS-SES 字段映射提取方法

## 场景
从 Excel 转换文件（`【中金财富】新策略平台接口转换_yyyymmdd.xlsx`）提取老接口字段到新接口字段的映射，生成 Robot Framework 关键字。

## Excel 结构分析

### Sheet 命名格式
- `委托查询-10388301` → 老接口 10388301，新接口 12001001
- `委托查询-10388301(12001003)` → 老接口 10388301，新接口 12001003

### 行0：功能号定义
```
列0: 老平台功能号：10388301
列6: 新平台功能号：12001001
```

### 入参映射区域（行4起，到"出参映射"前结束）
```
列0: 老平台字段名
列1: 老平台列代码 (如 CUACCT_CODE)
列6: 新平台字段名
列7: 新平台列代码 (如 cash_acct)
```

### 常见问题

1. **标题行被误加**：行3有时是`老平台列代码`标题行，需跳过
2. **`—`符号**：无映射时显示为`—`，需过滤
3. **同一老接口多sheet**：如10388301对应12001001和12001003，需用`{old_func}_{new_func}`作为关键字名避免覆盖
4. **`nan`空值**：pandas读取空单元格返回`nan`，需过滤

## 关键代码逻辑

```python
import pandas as pd
import re

file1_path = r"【中金财富】新策略平台接口转换_20260525_fixed.xlsx"
xl = pd.ExcelFile(file1_path)

for sheet in xl.sheet_names:
    df = pd.read_excel(file1_path, sheet_name=sheet, header=None)
    
    # 提取功能号
    row0 = df.iloc[0]
    old_func_val = str(row0.iloc[0]) if pd.notna(row0.iloc[0]) else ''
    new_func_val = str(row0.iloc[6]) if pd.notna(row0.iloc[6]) else ''
    
    old_match = re.search(r'(\d+)', old_func_val)
    new_match = re.search(r'(\d+)', new_func_val)
    
    old_func = old_match.group(1) if old_match else None
    new_func = new_match.group(1) if new_match else None
    
    if not old_func:
        continue
    
    # 关键字名用 {old_func}_{new_func} 保证唯一
    key = f"{old_func}_{new_func}" if new_func else old_func
    
    # 解析入参映射
    in_mappings = {}
    for idx in range(4, len(df)):
        row = df.iloc[idx]
        
        old_field = str(row.iloc[0]) if pd.notna(row.iloc[0]) else ''
        old_code = str(row.iloc[1]) if pd.notna(row.iloc[1]) else ''
        new_code = str(row.iloc[7]) if pd.notna(row.iloc[7]) else ''
        
        # 跳过空行和分隔行
        if old_field.startswith('===') or old_field.startswith("'==="):
            continue
        if old_field == '出参映射':
            break
        if not old_code or old_code in ('nan', '老平台列代码'):
            continue
        
        # 只添加有有效映射的行
        if new_code and new_code not in ('nan', '—', ''):
            in_mappings[old_code] = new_code
    
    # 生成RF关键字...
```

## 生成的关键字格式

```robot
*** Settings ***
Library           Collections
Library           MaCliApiTest
Resource          init.robot

*** Keywords ***

# 老接口 10388301 → 新接口 12001001 字段映射
Get Old To New Mapping 10388301_12001001
	${old_to_new}=    Create Dictionary
	Set To Dictionary    ${old_to_new}    CUACCT_CODE    cash_acct
	Set To Dictionary    ${old_to_new}    CUACCT_TYPE    cash_acct_type
	...
	RETURN    ${old_to_new}
```

## 当前映射文件
- 路径: `KSMP_SES_接口测试\robot_tests_win\old_to_new_mapping.robot`
- 关键字: 8个（覆盖7个老接口，部分有多于一个新接口映射）

## Excel styles.xml 损坏处理
如果 Excel 文件无法正常读取，先用 zipfile 修复：
```python
import zipfile, shutil, os

file1_path = r"xxx_fixed.xlsx"
fixed_path = r"xxx_fixed_temp.xlsx"

with zipfile.ZipFile(file1_path, 'r') as z:
    with zipfile.ZipFile(fixed_path, 'w', zipfile.ZIP_DEFLATED) as nz:
        for item in z.infolist():
            if item.filename == 'xl/styles.xml':
                continue  # 删除损坏的styles.xml
            nz.writestr(item, z.read(item.filename))
```
