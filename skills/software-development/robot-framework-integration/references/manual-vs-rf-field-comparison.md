# 手工测试用例 vs RF field_definitions.robot 对比方法

## 背景

SES 接口测试存在两套数据源：
1. **手工测试用例 xlsx**（`D:\中金财富新策略执行平台\KSMP_SES_接口测试\SES_*.xlsx`）—— 人工编写的测试用例，含必填/非必填字段定义
2. **field_definitions.robot**（`Get Interface N` 关键字）—— RF 测试的字段数据来源

两套数据源需逐接口逐字段对比，确保必填性定义一致。

## 对比代码模板

```python
import openpyxl, os, re

base = "D:/中金财富新策略执行平台/KSMP_SES_接口测试"

# Step 1: Read manual test cases from xlsx
manual_tests = {}
for fname in sorted(os.listdir(base)):
    if not fname.endswith('.xlsx') or not fname.startswith('SES_'):
        continue
    path = os.path.join(base, fname)
    wb = openpyxl.load_workbook(path, data_only=True)
    ws = wb.active
    fid = fname.split('_')[1]  # e.g. "12000001"
    
    required_fields = []
    optional_fields = []
    
    for row in ws.iter_rows(values_only=True):
        if not row[1] or '验证' not in str(row[1]):
            continue
        name = str(row[1])
        desc = str(row[10]) if len(row) > 10 else ''
        # 提取 FIX_ID:数字 英文名
        m = re.search(r'FIX_ID:(\d+)\s+(\w+)', desc)
        if m:
            fix_id, ename = m.group(1), m.group(2)
            if '缺失' in name and '返回错误' in name:
                required_fields.append((fix_id, ename))
            elif '不传' in name and '正常处理' in name:
                optional_fields.append((fix_id, ename))
    
    manual_tests[fid] = {'required': required_fields, 'optional': optional_fields}

# Step 2: Read RF field_definitions.robot
fd_path = "D:/中金财富新策略执行平台/KSMP_SES_接口测试/robot_tests_win/field_definitions.robot"
with open(fd_path, "r", encoding="utf-8", errors="replace") as f:
    fd_content = f.read()

rf_fields = {}
for match in re.finditer(r'Get Interface (\d+)\s*\n', fd_content):
    fid = match.group(1)
    start = match.start()
    next_match = re.search(r'\nGet Interface \d+\s*\n', fd_content[start+10:])
    end = start + 10 + next_match.start() if next_match else len(fd_content)
    block = fd_content[start:end]
    in_list = re.findall(r'Append To List\s+\$\{in_list\}\s+(\w+)', block)
    req_list = re.findall(r'Append To List\s+\$\{req_list\}\s+(\w+)', block)
    rf_fields[fid] = {'in_list': in_list, 'req_list': req_list}

# Step 3: Compare
for fid in manual_fids:
    m_req = set(e[1] for e in manual_tests[fid]['required'])
    m_opt = set(e[1] for e in manual_tests[fid]['optional'])
    rf_req = set(rf_fields[fid]['req_list'])
    rf_in = set(rf_fields[fid]['in_list'])
    m_all = m_req | m_opt

    extra_req = rf_req - m_all          # RF必填 > 手工必填 → 严重
    missing_req = m_req - rf_req       # 手工必填 > RF必填 → 严重
    extra_in = rf_in - m_all           # RF有，手工没有 → 注意
    missing_in = m_opt - rf_in         # 手工非必填RF没有 → 严重
```

## 已知冲突（SES接口）

| 接口 | 问题 | RF状态 | 手工状态 | 修复建议 |
|------|------|--------|---------|---------|
| 12000001 | strategy_param | RF req_list有 | 手工非必填 | 从req_list移除 |
| 12000007 | 4字段 | RF req_list有 | 手工无必填 | 从req_list移除全部4个 |
| 12001001 | 57字段缺失 | in_list几乎空 | 57个非必填 | 需补充完整字段定义 |
| 12001003 | query_flag/query_num | RF req_list无 | 手工必填 | 加入req_list + 补充52个in字段 |
| 12001004 | 同上 | 同上 | 同上 | 同上 |
| 12001005 | 同上 | 同上 | 同上 | 同上 |
| 12000021 | strategy_no | RF req_list有 | 手工非必填 | 以服务器实际执行为准（已修正） |

## 关键发现

- **12000007（策略启停）**：SES XML中是stub接口无字段定义，手工测试确认无KCOS映射字段，RF req_list中的字段全应移除
- **12001001/103/104/105（查询类接口）**：手工Excel中定义了57/52/48/30个非必填字段，RF定义严重不完整，需从手工xlsx逐个补充
- **大小写差异**：手工xlsx中 `query_flag` vs `QUERY_FLAG`，同一字段名大小写不一致，RF和手工各自大小写不同，需统一
