# DOCX 接口文档提取技术

本文档记录从 Word `.docx` 文件中提取接口定义的方法，适用于无法直接读取 XML 接口文档时的备选方案。

## DOCX 内部结构

DOCX 本质是 ZIP 压缩包，主内容在 `word/document.xml` 中。表格数据以 `<w:tbl>` 结构存储。

## 核心提取函数

```python
import zipfile, xml.etree.ElementTree as ET

def read_docx_text(path):
    """从 DOCX 中提取纯文本（每段一行）"""
    with zipfile.ZipFile(path, 'r') as z:
        with z.open('word/document.xml') as f:
            tree = ET.parse(f)
            root = tree.getroot()
            NS = 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'
            paragraphs = []
            for para in root.iter(f'{{{NS}}}p'):
                texts = []
                for t in para.iter(f'{{{NS}}}t'):
                    if t.text:
                        texts.append(t.text)
                line = ''.join(texts).strip()
                if line:
                    paragraphs.append(line)
            return '\n'.join(paragraphs)
```

## 两种文档格式

### 格式A：6行一段（KCOS查询/极速交易/KS4_SES）

每个字段占 **6 行连续文本**（每个单元格占一行）：
```
中文名（如：实体编码）
entity_code
VARCHAR(32)
X
20055
说明文字...
```
识别规则：第1行是中文（有汉字），第2行是英文代码（下划线+小写字母），第3行是类型，第4行是必填标记，第5行是FIX域。

```python
def extract_6line(text, prefix="103"):
    """6行格式接口提取"""
    lines = text.split('\n')
    interfaces = []
    current = None
    state = 'idle'
    i = 0
    while i < len(lines):
        line = lines[i].strip()
        # 接口编号
        m = re.match(r'^功能编号[：:]\s*(\d+)', line)
        if m:
            if current:
                interfaces.append(current)
            current = {'id': prefix + m.group(1), 'name': '', 'type': '',
                       'in_params': [], 'out_params': []}
            state = 'idle'
            # 同行的名称/类型
            rest = line[len(m.group(0)):]
            m2 = re.search(r'功能名称[：:]\s*(.+)', rest)
            if m2: current['name'] = m2.group(1).strip()
            m3 = re.search(r'功能类型[：:]\s*(.+)', rest)
            if m3: current['type'] = m3.group(1).strip()
            i += 1; continue
        if current is None: i += 1; continue
        # 名称（下一行）
        if not current['name'] and re.match(r'^功能名称[：:]\s*(.+)', line):
            current['name'] = re.match(r'^功能名称[：:]\s*(.+)', line).group(1).strip()
            i += 1; continue
        # 类型（下一行）
        if not current['type'] and re.match(r'^功能类型[：:]\s*(.+)', line):
            current['type'] = re.match(r'^功能类型[：:]\s*(.+)', line).group(1).strip()
            i += 1; continue
        # 入参区域
        if re.match(r'^功能入参[：:]?\s*$', line):
            state = 'in'; i += 1
            while i < len(lines) and ('列代码' in lines[i] or not lines[i].strip()
                                       or re.match(r'^[-|]+$', lines[i].strip())):
                i += 1
            continue
        # 出参区域
        if re.match(r'^功能出参[：:]?\s*$', line):
            state = 'out'; i += 1
            while i < len(lines) and ('列代码' in lines[i] or not lines[i].strip()
                                       or re.match(r'^[-|]+$', lines[i].strip())):
                i += 1
            continue
        # 下一个接口
        if state != 'idle' and re.match(r'^功能编号', line):
            interfaces.append(current); current = None; state = 'idle'; continue
        if state != 'idle' and any(kw in line for kw in ['调用示例', '功能简介', '说明及注意事项', '版本号']):
            state = 'idle'; i += 1; continue
        # 6行一段字段提取
        if state in ('in', 'out') and not re.match(r'^[-|]+$', line) and line:
            if (i + 5 < len(lines) and lines[i].strip() and lines[i+1].strip()
                and not re.match(r'^[X√]$', lines[i].strip())
                and not re.match(r'^[X√]$', lines[i+1].strip())
                and not re.match(r'^[A-Z_()0-9]+$', lines[i].strip())   # 第1行非全大写（中文名）
                and re.match(r'^[a-z_][a-zA-Z0-9_]*$', lines[i+1].strip())):  # 第2行像英文代码
                param = {
                    'name': lines[i].strip(),
                    'code': lines[i+1].strip(),
                    'type': lines[i+2].strip(),
                    'required': lines[i+3].strip(),
                    'fix': lines[i+4].strip(),
                    'desc': lines[i+5].strip() if i+5 < len(lines) else ''
                }
                if state == 'in': current['in_params'].append(param)
                else: current['out_params'].append(param)
                i += 6; continue
        i += 1
    if current: interfaces.append(current)
    return interfaces
```

### 格式B：同行 `|` 分隔（KCOS事务/内部/柜面）

同一行内用 `|` 分隔各列，格式如 `中文名 | 英文名 | 类型 | 必填 | FIX域 | 说明`

```python
def extract_inline(text, prefix="103"):
    """同行 | 分隔格式接口提取"""
    lines = text.split('\n')
    interfaces = []
    current = None
    state = 'idle'
    for line in lines:
        line = line.strip()
        if not line: continue
        # 同一行格式：功能编号：XXX 功能名称：XXX 功能类型：XXX
        m = re.match(r'^功能编号[：:]\s*(\d+)\s*功能名称[：:]\s*(.+?)\s*功能类型[：:]\s*(.+?)\s*$', line)
        if m:
            if current: interfaces.append(current)
            current = {'id': prefix + m.group(1), 'name': m.group(2).strip(),
                       'type': m.group(3).strip(), 'in_params': [], 'out_params': []}
            state = 'idle'; continue
        if current is None: continue
        if re.match(r'^功能入参[：:]?\s*$', line): state = 'in'; continue
        if re.match(r'^功能出参[：:]?\s*$', line): state = 'out'; continue
        if state != 'idle' and any(kw in line for kw in ['调用示例', '功能简介', '说明及注意事项']):
            state = 'idle'; continue
        if state in ('in', 'out') and '|' in line:
            parts = [p.strip() for p in re.split(r'\s*[|]\s*', line)]
            if len(parts) >= 2 and parts[0].strip() and parts[1].strip():
                skip = ['列名', '参数名称', '字段名', '参数代码', '列代码']
                if any(sw in parts[0] for sw in skip): continue
                if all(re.match(r'^[-]+$', p) for p in parts if p.strip()): continue
                param = {'name': parts[0], 'code': parts[1]}
                if len(parts) >= 3: param['type'] = parts[2]
                if len(parts) >= 4: param['required'] = parts[3]
                if len(parts) >= 5: param['fix'] = parts[4]
                if len(parts) >= 6: param['desc'] = parts[5]
                if state == 'in': current['in_params'].append(param)
                else: current['out_params'].append(param)
    if current: interfaces.append(current)
    return interfaces
```

## 各文档格式速查

| 文档 | 格式 | 字段行数 |
|------|------|----------|
| KCOS事务功能标准接口文档 | 格式B（同行`\|`） | 6列 |
| KCOS内部功能标准接口文档 | 格式B（同行`\|`） | 6列 |
| KCOS柜面功能标准接口文档 | 格式B（同行`\|`） | 6列 |
| KCOS查询功能标准接口文档 | 格式A（6行一段） | 6列 |
| KS4_SES_策略业务接口_20260527 | 格式A（6行一段） | 6列（入参含Qstep_tag列） |
| 极速交易系统-交易查询接口 | 格式A（6行一段） | 6列 |
| 极速交易系统-参数管理接口 | 格式A（6行一段） | 6列 |
| 极速交易系统-对接辅助接口 | 格式A（6行一段） | 6列 |
| 极速交易系统-融资融券接口 | 格式A（6行一段） | 6列 |

## SES 特殊字段 Qstep_tag

KS4_SES 策略接口的入参第6列不是"说明"，而是 `Qstep_tag`（步骤标签）：
```
中文名 | 英文名 | 类型 | 必填 | FIX域 | Qstep_tag
```
出参仍然是 5 列（中文名|英文名|类型|FIX域|说明）。

## 提取字典章节

```python
def extract_dicts(text):
    lines = text.split('\n')
    dicts = {}
    current_dict = None
    for line in lines:
        line = line.strip()
        if not line: continue
        # 如 "2.1 交易系统字典[SUBSYS]"
        m = re.match(r'^(\d+\.\d+)\s+\[(.+?)\](.*)', line)
        if m:
            current_dict = m.group(2).strip()
            dicts[current_dict] = []
        elif current_dict and line:
            skip = ['字典', '代码', '说明', '类型', '---']
            if any(h in line for h in skip): continue
            dicts[current_dict].append(line)
    return dicts
```

## 关键识别技巧

### 判断第1行是否为中文字段名

```python
# 正确：中文名行不是全大写英文
not re.match(r'^[A-Z_()0-9]+$', lines[i].strip())

# 正确：英文代码行是下划线开头的小写字母
re.match(r'^[a-z_][a-zA-Z0-9_]*$', lines[i+1].strip())
```

### 跳过表头和分隔线

```python
# 跳过包含'列代码'/'列名'的行
if '列代码' in lines[i] or '列名' in lines[i]: i += 1; continue

# 跳过全'-'或全'|'的分隔线
if re.match(r'^[-|]+$', lines[i].strip()): i += 1; continue

# 跳过空白行
if not lines[i].strip(): i += 1; continue
```

## execute_code 沙箱限制

`execute_code` 每次启动**全新 Python 进程**，不保留变量/import/函数。批量提取时需将所有逻辑写在同一脚本中，不要拆分多次调用。

## 知识库输出结构

提取结果可生成两种格式：

**Markdown 知识库**：适合人类阅读，包含接口列表、字段定义表、字典定义
**JSON 结构化数据**：适合程序调用，包含完整接口+字段数据

```json
{
  "generated": "2026-05-30",
  "interfaces": {
    "KCOS事务": [{ "id": "10388101", "name": "策略委托", "type": "事务功能",
                   "in_params": [{"name": "实体编码", "code": "entity_code", "type": "VARCHAR(32)", ...}] }]
  },
  "dicts": { "SUBSYS": ["值1", "值2", ...] }
}
```
