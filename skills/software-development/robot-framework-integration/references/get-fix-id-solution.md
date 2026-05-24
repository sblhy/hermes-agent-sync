# Macliapitest — Get FIX ID / 获取字段中文名 解决方案 (May 20, 2026)

## 验证过的正确方案

`Get FIX ID From English Name` 和 `获取字段中文名` 两个关键词，用 **Evaluate + dict.get().get()** 模式，一次 Python 表达式搞定，不依赖 `Run Keyword If` 链：

```robot
Get FIX ID From English Name
    [Arguments]    ${func_id}    ${field_name}
    ${result}=    Evaluate
    ...    {
    ...        '12000001': {'cl_strategy_no': '60000', 'broker_id': '10022', 'entity_code': '20055'},
    ...        '12000003': {'cl_strategy_no': '60000', 'strategy_no': '60001'}
    ...    }
    ...    .get(str($func_id), {}).get(str($field_name), '')
    [Return]    ${result}
```

`获取字段中文名` 同理，只需替换最内层 value。

## 生成脚本（从 docx）

```python
import re, zipfile
from xml.etree import ElementTree as ET
from collections import OrderedDict

docx_path = r"E:\金证上海总部\中金财富新策略执行平台\KS4_SES_策略业务接口.docx"
common_path = r"E:\金证上海总部\中金财富新策略执行平台\KSMP_SES_接口测试\robot_tests_win\common.robot"

# 解析 docx
with zipfile.ZipFile(docx_path) as z:
    with z.open("word/document.xml") as f:
        tree = ET.parse(f)

ns = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"}
body = tree.getroot().find(".//w:body", ns)

def parse_tbl(tbl):
    rows = tbl.findall(".//w:tr", ns)
    fields = []
    for row in rows[1:]:
        cells = row.findall("w:tc", ns)
        if len(cells) >= 5:
            cn = "".join(t.text or "" for t in cells[0].iter("{http://schemas.openxmlformats.org/wordprocessingml/2006/main}t")).strip()
            en = "".join(t.text or "" for t in cells[1].iter("{http://schemas.openxmlformats.org/wordprocessingml/2006/main}t")).strip()
            fix = "".join(t.text or "" for t in cells[4].iter("{http://schemas.openxmlformats.org/wordprocessingml/2006/main}t")).strip()
            if en and fix:
                fields.append({"cn": cn, "en": en, "fix": fix})
    return fields

it = {}
cur_iface = None
for elem in body:
    if elem.tag.endswith("}p"):
        text = "".join(t.text or "" for t in elem.iter("{http://schemas.openxmlformats.org/wordprocessingml/2006/main}t"))
        m = re.search(r"功能编号[：:]\s*(\d+)", text)
        if m:
            cur_iface = m.group(1)
    elif elem.tag.endswith("}tbl") and cur_iface:
        if cur_iface not in it:
            it[cur_iface] = elem

all_data = OrderedDict()
for fid in sorted(it.keys(), key=int):
    flds = parse_tbl(it[fid])
    if flds:
        all_data[fid] = flds

# 构建嵌套字典
fix_lookup = {}
cn_lookup = {}
for fid, fields in all_data.items():
    fix_lookup[fid] = {f["en"]: f["fix"] for f in fields}
    cn_lookup[fid] = {f["en"]: f["cn"] for f in fields}

fix_kw = """Get FIX ID From English Name
    [Arguments]    ${func_id}    ${field_name}
    ${result}=    Evaluate
    ...    {fix_dict}
    ...    .get(str($func_id), {{}}).get(str($field_name), '')
    [Return]    ${result}

""".format(fix_dict=repr(fix_lookup))

cn_kw = """获取字段中文名
    [Arguments]    ${func_id}    ${field_name}
    ${result}=    Evaluate
    ...    {cn_dict}
    ...    .get(str($func_id), {{}}).get(str($field_name), '')
    [Return]    ${result}

""".format(cn_dict=repr(cn_lookup))

print(f"fix_lookup: {len(fix_lookup)} interfaces, {sum(len(v) for v in fix_lookup.values())} fields")
print(fix_kw[:300])
```

## 三层 bug 解释

| Bug | 现象 | 原因 |
|-----|------|------|
| `else '${result}'` 展开 | 链式 Evaluate 总是返回空 | RF 把 `'${result}'` 展开成 `''` 再传给 Evaluate |
| `ELSE IF` on `...` 行 | "No keyword with name 'ELSE IF' found" | RF 把 `ELSE IF` 当关键词调用，不当控制流 |
| 类型比较 | 条件永远不匹配 | `${func_id}` 是 int，条件用字符串字面量 |

## 验证测试

```robot
*** Test Cases ***
Test Match First
    ${r}=    Get Fix Id    12000001    cl_strategy_no
    Should Be Equal As Strings    ${r}    60000

Test Match Third
    ${r}=    Get Fix Id    12000003    cl_strategy_no
    Should Be Equal As Strings    ${r}    60000

Test No Match
    ${r}=    Get Fix Id    12000001    nonexistent
    Should Be Equal As Strings    ${r}    ${EMPTY}
```

结果：**3/3 PASS**

## Get All Base Params 正确实现（已验证 PASS）

**问题**：`Get Base Params 12000001` 是嵌入式参数关键词，不能通过变量调用 `${Get Base Params ${func_id}}`。必须用 `Evaluate` + `FOR` 循环。

**正确方案（已验证 PASS，_debug.robot 1/1）**：
```robot
Get All Base Params
    [Arguments]    ${func_id}
    ${params}=    Create Dictionary
    Set To Dictionary    ${params}    8810    8888
    Set To Dictionary    ${params}    8811    1
    Set To Dictionary    ${params}    8812    PC
    Set To Dictionary    ${params}    8813    F
    Set To Dictionary    ${params}    8814    0
    Set To Dictionary    ${params}    8815    ${func_id}
    Set To Dictionary    ${params}    8821    101
    Set To Dictionary    ${params}    8826    0
    Set To Dictionary    ${params}    8920    ${EMPTY}
    ${business}=    Evaluate    {"12000001": {"60000": "", "60134": "", ...}, ...}.get(str($func_id), {})
    ${biz_keys}=    Get Dictionary Keys    ${business}
    FOR    ${k}    IN    @{biz_keys}
        Set To Dictionary    ${params}    ${k}    ${EMPTY}
    END
    [Return]    ${params}
```

**验证结果**：
- `_debug.robot` 测试：**1/1 PASS**
- `${params}= Get All Base Params    12000001` → 39 个 key（9 协议固定 + 30 业务字段）
- dryrun：932/932 PASS
- 实际运行：932/0/932 FAIL（`JSONDecodeError` — 后端 `10.210.6.221:42000` 无应用层响应，不是关键词逻辑问题）

**关键发现**：`FOR    ${k}    IN    @{business.keys()}` 报错 `SyntaxError: can't parse '...@{business.keys()}'`。必须用 `Get Dictionary Keys` 先获取列表。

## 构建完整 common.robot 的 Python 脚本

```python
import re, zipfile
from xml.etree import ElementTree as ET
from collections import OrderedDict

docx_path = r"E:\金证上海总部\中金财富新策略执行平台\KS4_SES_策略业务接口.docx"
common_path = r"E:\金证上海总部\中金财富新策略执行平台\KSMP_SES_接口测试\robot_tests_win\common.robot"

with zipfile.ZipFile(docx_path) as z:
    with z.open("word/document.xml") as f:
        tree = ET.parse(f)

ns = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"}
body = tree.getroot().find(".//w:body", ns)

def parse_tbl(tbl):
    rows = tbl.findall(".//w:tr", ns)
    fields = []
    for row in rows[1:]:
        cells = row.findall("w:tc", ns)
        if len(cells) >= 5:
            cn = "".join(t.text or "" for t in cells[0].iter("{...}t")).strip()
            en = "".join(t.text or "" for t in cells[1].iter("{...}t")).strip()
            fix = "".join(t.text or "" for t in cells[4].iter("{...}t")).strip()
            if en and fix:
                fields.append({"cn": cn, "en": en, "fix": fix})
    return fields

it = {}
cur_iface = None
for elem in body:
    if elem.tag.endswith("}p"):
        text = "".join(t.text or "" for t in elem.iter("{...}t"))
        m = re.search(r"功能编号[：:]\s*(\d+)", text)
        if m:
            cur_iface = m.group(1)
    elif elem.tag.endswith("}tbl") and cur_iface:
        if cur_iface not in it:
            it[cur_iface] = elem

all_data = OrderedDict()
for fid in sorted(it.keys(), key=int):
    flds = parse_tbl(it[fid])
    if flds:
        all_data[fid] = flds

fix_lookup = {}
cn_lookup = {}
business_params = {}
for fid, fields in all_data.items():
    fix_lookup[fid] = {f["en"]: f["fix"] for f in fields}
    cn_lookup[fid] = {f["en"]: f["cn"] for f in fields}
    business_params[fid] = {f["fix"]: f["cn"] for f in fields}

# 写入 common.robot（全量重建，用 Python 脚本）
content = build_common_robot(all_data, fix_lookup, cn_lookup, business_params)
with open(common_path, 'w', encoding='utf-8', newline='\n') as f:
    f.write(content)
print(f"Written: {len(content)} chars")
```

## 974 处 `common.` 前缀修复

```python
import os
test_dir = r"E:\金证上海总部\中金财富新策略执行平台\KSMP_SES_接口测试\robot_tests_win"
for fname in os.listdir(test_dir):
    if not fname.endswith(".robot"):
        continue
    fpath = os.path.join(test_dir, fname)
    with open(fpath, "r", encoding="utf-8") as f:
        content = f.read()
    new = content.replace("    common.", "    ")
    if new != content:
        with open(fpath, "w", encoding="utf-8", newline="\n") as f:
            f.write(new)
        print(f"Fixed {fname}: {content.count('    common.')} replacements")
```

结果：**974 处修复**，修复后 dryrun 36/36 PASS（12000001 文件）。

`execute_code`'s `write_file()` 约在 5000 字节处静默截断。common.robot 约 260000 字符，任何通过 write_file 重写都会截断。

正确做法：
```python
script = r'''
with open(common_path, 'w', encoding='utf-8', newline='\n') as f:
    f.write(content)
print(f"Written: {len(content)}")
'''
with open(r"C:\Users\li527\AppData\Local\Temp\_rebuild.py", 'w') as f:
    f.write(script)
subprocess.run(['python', r"C:\Users\li527\AppData\Local\Temp\_rebuild.py"], check=True)
```

## 后端 10.210.6.221:42000 状态

- TCP 连通：0.04s 握手成功
- 应用层：返回空响应，`json.loads(b'')` 抛出 `JSONDecodeError`
- ssl=0：已确认
- 可能原因：VPN未连接 / 会话未登录 / 服务进程未启动 / 服务器配置问题
