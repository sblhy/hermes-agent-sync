# Robot Framework 测试用例与接口映射Excel同步

## 场景
KCOS→SES接口转换文档（Excel）中的功能号映射关系变更时，需同步更新手工测试用例(xlsx)和Robot Framework自动化用例(robot)。

## 典型文件对

| 源文档 (Excel) | 手工用例 (xlsx) | Robot用例 (robot) |
|---|---|---|
| `【中金财富】新策略平台接口转换_20260525.xlsx` | `KCOS_SES_适配器转发_手工测试用例.xlsx` | `转发_*_10388xxx_YYYYY.robot` |

文件名格式：`转发_{业务}_{old_func}_{new_func}.robot`

## 同步修改清单

### 1. Excel手工用例
修改`关联需求编号`列（格式 `old_func/new_func`），通常在第4列。

```python
from openpyxl import load_workbook

wb = load_workbook('手工测试用例.xlsx')
ws = wb['普通单委托_10388101']

for row in range(2, ws.max_row + 1):
    if ws.cell(row, 4).value == '10388101/12000020':
        ws.cell(row, 4).value = '10388101/12000030'

wb.save('手工测试用例.xlsx')
```

### 2. Robot用例文件
当new_func变更时，需要**重命名文件 + 内容替换**两步走：

```python
import os

robot_dir = r"E:\金证上海总部\中金财富新策略执行平台\KSMP_SES_接口测试\robot_tests_win"

old_name = '转发_普通单委托_转发_10388101_12000020.robot'
new_name = '转发_普通单委托_转发_10388101_12000030.robot'
old_func = '12000020'
new_func = '12000030'

old_path = os.path.join(robot_dir, old_name)
new_path = os.path.join(robot_dir, new_name)

with open(old_path, 'r', encoding='utf-8') as f:
    content = f.read()

# 内容替换
new_content = content.replace(old_func, new_func)

# 保存新文件
with open(new_path, 'w', encoding='utf-8') as f:
    f.write(new_content)

# 删除旧文件
os.remove(old_path)
```

## openpyxl读取Excel失败的处理

openpyxl 3.1.x偶发`TypeError: expected <class 'openpyxl.styles.fills.Fill'>`，原因是`xl/styles.xml`中的`<fills>`块损坏。

### 修复方法：zipfile直接修补

```python
import zipfile, re, shutil

def fix_corrupted_xlsx(src_path, dst_path=None):
    """修复openpyxl无法读取的Excel( fills标签损坏)"""
    if dst_path is None:
        dst_path = src_path + ".fixed.xlsx"
    
    with zipfile.ZipFile(src_path, 'r') as zin:
        styles = zin.read("xl/styles.xml").decode('utf-8')
    
    # 保留前两个标准fill，丢弃自定义fill
    fixed_fills = '<fills count="2"><fill><patternFill patternType="none"/></fill><fill><patternFill patternType="gray125"/></fill></fills>'
    styles_fixed = re.sub(r'<fills count="\d+">.*?</fills>', fixed_fills, styles, flags=re.DOTALL)
    
    with zipfile.ZipFile(src_path, 'r') as zin:
        with zipfile.ZipFile(dst_path, 'w', zipfile.ZIP_DEFLATED) as zout:
            for item in zin.namelist():
                if item == "xl/styles.xml":
                    zout.writestr(item, styles_fixed.encode('utf-8'))
                else:
                    zout.writestr(item, zin.read(item))
    
    return dst_path
```

使用：`fixed_path = fix_corrupted_xlsx('原文件.xlsx')`

## 注意事项

- Excel关联需求编号是**跨文件引用**，变更后必须同步robot文件名和内容
- `field_definitions.robot`中的`Get Interface XXXXX`关键字是SES原生接口定义，与KCOS→SES转发映射编号不同，**不随Excel变更修改**
- Robot用例中`Call Api By Func Id`调用的功能号是SES侧接口号，与转发文件名中的new_func一致
