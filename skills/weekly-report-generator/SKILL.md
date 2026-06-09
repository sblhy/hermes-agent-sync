---
name: weekly-report-generator
description: 根据周报内容txt文件和xlsx模板，自动生成填写好的周报xlsx文件。支持交互式调整：删除项目行、重新分配每日工时（确保每天合计1.0）。当用户提到"生成周报"、"填写周报"、"周报xlsx"、"根据周报内容生成"时使用此skill。
---

# 周报生成器

## 输入文件

| 文件 | 说明 |
|------|------|
| `本周周报内容.txt` | 本周工作内容摘要（自然语言描述） |
| `上周周报内容.txt` | 上周工作内容摘要（可选参考） |
| `周报模板.xlsx` | Excel模板，从中读取列结构和格式 |
| `本周周报_YYYYMMDD.xlsx` | **上周周报xlsx（最重要参考）**：用于提取项目名称(D)、项目编码(P)、工时分配模式、进展/计划格式 |

> ⚠️ **DOS与容器环境下的工具选择**：在Windows上，含中文路径的文件**不要用`read_file`工具**（会报binary/encoding错误）。`terminal`工具也可能因工作目录在容器中不存在而崩溃（`No such file or directory`）。**优先使用`execute_code`做所有文件操作**——它启动独立Python进程，能正确处理Windows绝对路径（`r"E:\路径"`）和中文编码，且读写文件均比`read_file`/`terminal`更可靠。所有openpyxl操作也应在`execute_code`中运行。

## 文件发现技巧（Windows中文路径）

```python
import glob, os
home = os.path.expanduser("~")
# 搜索周报相关文件
for p in ["*周报*", "*周报模板*"]:
    files = glob.glob(os.path.join(home, "**", p), recursive=True)
# 或直接检查已知目录
path = r"E:\AI学习笔记"
if os.path.exists(path):
    files = os.listdir(path)
    weekly = [f for f in files if "周报" in f]
```

## 列结构（Sheet1）

| 列 | 字段 | 说明 |
|----|------|------|
| A | 选择项目 | 如：研发项目 |
| B | 任务类型 | 如：研发项目 |
| C | 项目任务类型 | 如：研发项目 |
| D | 项目名称 | 如：金证策略投研系统 |
| E | 工作内容/进场事项 | 子项目名称，如：中金财富策略执行平台 |
| F-L | 周一到周日 | 当天工时（小数，如0.5），未工作填None |
| M | 进展情况 | 本周进展，多条用\n分隔，格式"1. xxx\n2. xxx" |
| N | 下周计划 | 下周计划，同上格式 |
| O | 客户名称 | 通常留空 |
| P | 项目编码 | 如：JZGFCP-2024041 |
| Q | 项目经理 | 通常留空 |
| R | 合同号 | 通常留空 |
| S | 立项号 | 通常留空 |
| T | F-岗位名称 | 如：主管测试工程师 |

## 工作流

### 第一步：读取模板格式
```python
from openpyxl import load_workbook
wb = load_workbook('周报模板.xlsx')
ws = wb['Sheet1']
# 读取列宽、字体等格式，后续复用
```

### 第二步：读取上周周报xlsx作为格式参考
用`execute_code`读取`本周周报_YYYYMMDD.xlsx`（上周文件），获取：
- 项目名称（D列）和项目编码（P列）
- 工时分配模式（参考但不一定照搬）
- 进展情况/下周计划的格式（条目编号、换行方式）
- 岗位名称（T列，通常为"主管测试工程师"）

### 第三步：解析本周内容

> ⚠️ **内容结构**：典型的`本周周报内容.txt`常有两个层次——`更新要点`（短摘要，bullet point列表）和`完整总结`（结构化段落，按项目分节）。**优先从"完整总结"提取**，它通常按项目分小节（如"1. 中金财富策略执行平台""2. 甬兴Lite4项目"），信息更完整，适合提取进展条目。详见 [`references/content-parsing-pattern.md`](./references/content-parsing-pattern.md)。

从 `本周周报内容.txt` 中提取各项目：
- **项目名称（E列）**：对照上周xlsx的E列确定已有项目，新项目按内容识别
- **进展情况（M列）**：每个项目提取2~7条关键进展，格式`1. xxx\n2. xxx\n3. xxx`
  - 从"完整总结"中每小节抽取进度相关描述（测试进展、开发完成率、问题排查）
  - 标注进度百分比（如"进度50%"）作为重要维度
- **下周计划（N列）**：基于"待推进""下周继续""下一步"等描述提取3~5条
- **公共字段**：从上一期xlsx自动提取——D列（项目名称）、P列（项目编码）、T列（岗位名称），通常逐期不变

### 第四步：分配工时
- 每行（每个项目）设定周一到周五工时
- **每天各行工时之和必须等于1.0**
- 周六、周日如无工作填None
- 按重要程度/工作量分配，可后续交互调整

### 第五步：生成xlsx
```python
from openpyxl import load_workbook
from openpyxl.styles import Font, Alignment

wb = load_workbook('周报模板.xlsx')
ws = wb['Sheet1']

# 清空第2行及以后的数据
for row in ws.iter_rows(min_row=2, max_row=ws.max_row):
    for cell in row:
        cell.value = None

def make_font():
    return Font(name='Segoe UI', size=10.5, color='FF131D2E')

def make_align():
    return Alignment(vertical='center', wrap_text=True)

# 写入每行数据
for row_idx, row_data in enumerate(data_rows, start=2):
    for col_letter, value in row_data.items():
        cell = ws[f'{col_letter}{row_idx}']
        cell.value = value if value != 0 else None
        cell.font = make_font()
        cell.alignment = make_align()

# 保存
wb.save('本周周报_YYYYMMDD.xlsx')
```

### 第六步：交互调整
生成后询问用户是否需要调整：
- **删除某行**：直接删除该行 `ws.delete_rows(行号)`
- **重新分配工时**：用户指定优先级后重新计算，确保每天合计=1.0
- **修改进展/计划**：直接更新对应单元格

## 工时分配规则

- 每天（周一~周五）所有项目工时之和 = **1.0**
- 工时值取0.1的整数倍（0.1, 0.2, 0.3...）
- 常见分配模式（3个项目）：
  - 主项目 0.5 / 次项目 0.3 / 辅项目 0.2
  - 主项目 0.6 / 次项目 0.3 / 辅项目 0.1
  - 均等 0.4 / 0.3 / 0.3

## 格式规范

| 项目 | 规范 |
|------|------|
| 字体 | Segoe UI，10.5pt，颜色 #131D2E |
| 对齐 | 垂直居中 + 自动换行 |
| 进展/计划格式 | `1. xxx\n2. xxx\n3. xxx` |
| 文件名 | `本周周报_YYYYMMDD.xlsx`（日期为周结束日） |
| 行高 | M列内容较多的行设为80~120pt，普通行16.8pt |

## 输出示例

生成完毕后向用户展示汇总表格：

```
| 项目 | 周一 | 周二 | 周三 | 周四 | 周五 | 进展条数 |
|------|------|------|------|------|------|---------|
| 中金财富策略执行平台 | 0.5 | 0.5 | 0.4 | 0.4 | 0.5 | 7条 |
| 甬兴Lite4项目 | 0.1 | 0.2 | 0.2 | 0.2 | 0.1 | 3条 |
| 其他维护与支持 | 0.4 | 0.3 | 0.4 | 0.4 | 0.4 | 6条 |
| 每日合计 | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | — |
```

然后询问：**"是否需要调整？（可删除某行 / 重新分配工时 / 修改内容）"**
