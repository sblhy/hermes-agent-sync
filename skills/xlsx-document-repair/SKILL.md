---
name: xlsx-document-repair
description: Repair and manipulate project .xlsx artifacts (interface-mapping spreadsheets, manual test case templates) on Windows — fix styles.xml corruption, parse multi-sheet xlsx with dynamic column detection, work around Excel file locks, write back new versions. Trigger when user mentions xlsx损坏/styles.xml错误/Excel打不开/接口转换表/手工测试用例xlsx.
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [xlsx, openpyxl, excel, styles-xml, interface-mapping, test-case-template]
    related_skills: [xml-rf-test-generation]
---

# XLSX Document Repair and Manipulation

处理项目 .xlsx 文档的通用流程：修复 styles.xml 损坏 → 解析多 sheet 接口映射表 → 解析手工测试用例模板 → 输出修正版 .xlsx。重点：绕过 Excel 锁、动态识别列结构、不破坏原始数据。

> **核心原则**：
> - 修复后的 xlsx **不保留原始样式**（颜色/字体/列宽丢失），但**数据完整**。如需保留样式，先尝试 LibreOffice `soffice --headless --convert-to xlsx` 转换。
> - 项目里 .xlsx 经常是手工维护的"接口转换/字段映射"表，**不是 XML 接口定义源**——XML 才是 RF 测试的真相来源（见 `xml-rf-test-generation` skill）。
> - 修改前**先备份为 .bak**，再读写新文件。

## 适用场景

- xlsx 文件用 openpyxl 打开报 `TypeError: Fill() takes no arguments` / `IndexError: list index out of range` —— styles.xml 损坏
- 对比两份接口转换表的字段差异（0528 → 0601 类版本对比）
- 基于手工 xlsx 测试用例模板生成新版本
- 文件被 Excel 占用（PermissionError: [WinError 32]）时仍要读取

## 流程

### 1. 修复 styles.xml 损坏（核心陷阱）

**症状**：
```python
import openpyxl
wb = openpyxl.load_workbook("file.xlsx", data_only=True)
# TypeError: Fill() takes no arguments        ← styles.xml 自身结构错乱
# IndexError: list index out of range          ← styles.xml 缺失但 worksheet 仍引用
```

**完整修复脚本**（必须三步一起做）：

```python
import zipfile, shutil, os, re

MIN_STYLES = '''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<styleSheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">
<fonts count="1"><font><sz val="11"/><name val="Calibri"/></font></fonts>
<fills count="1"><fill><patternFill patternType="none"/></fill></fills>
<borders count="1"><border/></borders>
<cellStyleXfs count="1"><xf/></cellStyleXfs>
<cellXfs count="1"><xf/></cellXfs>
<cellStyles count="1"><cellStyle name="Normal" xfId="0" builtinId="0"/></cellStyles>
</styleSheet>'''

def fix_styles_v4(in_path):
    """三步修复: 删 styles.xml + 留最小占位 + 清空 worksheet 中所有 style 引用"""
    tmp = in_path + ".tmp.zip"
    with zipfile.ZipFile(in_path, 'r') as zin, zipfile.ZipFile(tmp, 'w', zipfile.ZIP_DEFLATED) as zout:
        for item in zin.infolist():
            data = zin.read(item.filename)
            if item.filename == "xl/styles.xml":
                continue  # 直接删除
            if item.filename.startswith("xl/worksheets/") and item.filename.endswith(".xml"):
                txt = data.decode("utf-8", errors="ignore")
                # 必须清空这三类引用，否则 openpyxl 索引越界
                txt = re.sub(r'\s+s="\d+"', '', txt)              # <c s="N">
                txt = re.sub(r'\s+style="\d+"', '', txt)          # <col style="N">
                txt = re.sub(r'\s+customFormat="1"', '', txt)     # <row customFormat="1">
                data = txt.encode("utf-8")
            zout.writestr(item, data)
    if os.path.exists(in_path): os.remove(in_path)
    shutil.move(tmp, in_path)
```

**陷阱进化**：
- v1（记忆里写错的）：只删 styles.xml → openpyxl 报 `IndexError: list index out of range` (column 维度索引)
- v2：加最小 styles.xml → column 索引 OK，但 cell 索引越界
- v3：删 styles.xml + 清 cell `s=` → col 索引越界
- **v4（最终）：删 styles.xml + 清 cell/col/row 全部 style 引用**

**为什么不是用 LibreOffice 转换**：用户工作流里 LibreOffice 经常没装/或装在 WSL 里不可用。直接 zipfile 重写更可靠。

### 2. 处理 Excel 文件锁

**症状**：`PermissionError: [WinError 32] 另一个程序正在使用此文件`

**解决方案**：先复制 `.bak` 到 `.xlsx` 临时文件（`.bak` 后缀 openpyxl 不识别），再处理：

```python
import shutil
bak = ".../file.xlsx.bak"
tmp = ".../file_临时.xlsx"  # 不要用 .bak 后缀
shutil.copy2(bak, tmp)
# 之后操作 tmp，清理时 os.remove(tmp)
```

**为什么有效**：Excel 锁的是原始文件，复制出来的副本无锁。

### 3. 解析多 sheet 接口映射 xlsx

**典型结构**（中金财富 新策略平台）：
- 每个 sheet = 一个接口（如 `条件单委托-10388101(12000001)`）
- 第 4 行 = 表头：`老平台字段名 | 老平台列代码 | 类型 | 必输 | FIX域 | (空) | 新平台字段名 | 新平台列代码 | 类型 | 必输 | FIX域 | 映射类型 | 转换规则`
- 第 3 行 = 分段标识：`"==== 入参映射 ===="` / `"==== 出参映射 ===="`（注意带前导引号 `"`）

**关键陷阱——表头方向不固定**：

不同 sheet 的表头方向不一致，**绝对不能假设列 7/8/11/12 的含义**：

| Sheet | 入参段表头 | 出参段表头 | 新平台列代码实际列号 |
|-------|-----------|-----------|------------------|
| 条件单委托(12000001) | 老→新 | **新→老**（反向！）| 入参 8 / 出参 8 |
| 普通单委托(12000030) | 老→新 | 老→新 | 入参 8 / 出参 8 |
| 普通单撤单(12000031) | 老→新 | 老→新 | 入参 8 / 出参 8 |
| 启停接口(12000007) | 老→新（**多了"字段说明"列**，列偏移+1）| 老→新（列偏移+1）| 入参 9 / 出参 9 |
| 委托查询-策略(12001001) | 老→新 | 新→老（反向）| 入参 8 / 出参 8 |
| 委托查询-委托(12001003) | 老→新 | 新→老（反向）| 入参 8 / 出参 8 |
| 成交查询(12001005) | 老→新 | 新→老（反向）| 入参 8 / 出参 8 |
| 子委托查询(12001004) | 老→新 | 新→老（反向）| 入参 8 / 出参 8 |

**绝对推荐：基于表头列名取值**（`find_col_by_header`），不要按列索引。

```python
def find_col_by_header(ws, header_row, name):
    """在表头行找指定列名，返回列号。允许多个匹配时返回第一个。"""
    for c in range(1, ws.max_column + 1):
        v = ws.cell(header_row, c).value
        if v and str(v).strip() == name:
            return c
    return None

def find_header_row(ws, marker="老平台字段名"):
    """找含 '字段名' 的表头行。多个时取最后一个（出参段表头）。"""
    headers = []
    for r in range(1, ws.max_row + 1):
        v = ws.cell(r, 1).value
        if v and "字段名" in str(v):
            headers.append(r)
    return headers[-1] if headers else None
```

**入参段解析器**（按表头取，老→新方向）：

```python
def parse_in_params(ws):
    hr = find_header_row(ws)
    if not hr: return []
    col_old_code = find_col_by_header(ws, hr, "老平台列代码") or 2
    col_new_code = find_col_by_header(ws, hr, "新平台列代码") or 8
    col_new_name = find_col_by_header(ws, hr, "新平台字段名") or 7
    col_new_req  = find_col_by_header(ws, hr, "必输") or 10  # 第二个必输(新平台)
    col_new_fix  = find_col_by_header(ws, hr, "FIX域") or 11  # 第二个FIX域
    col_map_type = find_col_by_header(ws, hr, "映射类型") or 12
    col_map_rule = find_col_by_header(ws, hr, "转换规则") or 13

    in_section, out = False, []
    for r in range(1, ws.max_row + 1):
        v1 = ws.cell(r, 1).value
        if v1:
            s = str(v1)
            if "==== 入参映射 ====" in s: in_section = True; continue
            if "==== 出参映射 ====" in s: in_section = False; break
        if in_section and r > hr:
            new_code = ws.cell(r, col_new_code).value
            new_name = ws.cell(r, col_new_name).value
            old_name = ws.cell(r, 1).value
            if not old_name: continue
            if not new_code: continue
            if str(new_code).strip() in ("—", "-"): continue
            if new_name and str(new_name).strip() in ("—", "-"): continue
            out.append({
                "row": r,
                "old_name": str(old_name).strip(),
                "old_code": str(ws.cell(r, col_old_code).value or "").strip(),
                "new_name": str(new_name).strip() if new_name else "",
                "new_code": str(new_code).strip(),
                "new_req":  str(ws.cell(r, col_new_req).value or "").strip(),
                "new_fix":  str(ws.cell(r, col_new_fix).value or "").strip(),
                "map_type": str(ws.cell(r, col_map_type).value or "").strip(),
                "map_rule": str(ws.cell(r, col_map_rule).value or "").strip(),
            })
    return out
```

**出参段解析器**（兼容反向表头——智能识别"新平台列代码"列）：

```python
def parse_out_params(ws):
    """出参段表头可能是"新→老"或"老→新"，智能识别:
       候选"新平台列代码"列 = 含英文小写蛇形命名的列（含数字下划线但不大写蛇形）
    """
    headers = []
    for r in range(1, ws.max_row + 1):
        v1 = ws.cell(r, 1).value
        if v1 and "字段名" in str(v1): headers.append(r)
    if not headers: return []
    hr = headers[-1]  # 最后一个 = 出参段表头

    col_map = {str(ws.cell(hr, c).value).strip(): c
               for c in range(1, ws.max_column + 1) if ws.cell(hr, c).value}

    in_section, out = False, []
    for r in range(hr + 1, ws.max_row + 1):
        v1 = ws.cell(r, 1).value
        if v1 and "====" in str(v1): break
        row = {k: ws.cell(r, c).value for k, c in col_map.items()}
        new_name = new_code = new_fix = None
        rule = ""
        # 两个候选：新平台字段名/新平台列代码 OR 老平台字段名/老平台列代码
        for cn, cc in [("新平台字段名", "新平台列代码"),
                       ("老平台字段名", "老平台列代码")]:
            if cn in col_map and cc in col_map:
                nn = row.get(cn); nc = row.get(cc)
                if nn and nc and str(nn) not in ("—", "-") and str(nc) not in ("—", "-"):
                    new_name = str(nn).strip()
                    new_code = str(nc).strip()
                    if "FIX域" in row and row["FIX域"] is not None:
                        try: new_fix = str(int(row["FIX域"]))
                        except: new_fix = str(row["FIX域"])
                    for rk in ["转换规则", "映射类型"]:
                        if rk in row and row[rk]: rule = str(row[rk]); break
                    break
        if not new_name: continue
        out.append({"new_name": new_name, "new_code": new_code,
                    "new_fix": new_fix or "", "rule": rule})
    return out
```

**陷阱**：
- 不要按固定列索引（如 `row[7]`）读——不同接口列数不同（普通单撤单 22 列 vs 条件单 13 列）
- `====` 分段标识有引号或没引号都有，用 `in` 模糊匹配
- 启停接口入参段多一列"字段说明"（F列），导致后面所有列号 +1——必须用 `find_col_by_header` 而不是硬编码列号
- **出参段表头方向可能反向**——条件单/委托查询/成交查询/子委托查询都是"新→老"方向（先新字段名再老字段名），用智能识别而非固定列号

### 4. 对比新旧版本（0528→0601 类）

```python
def keyf(f): return (f["section"], f["new_code"] or f["old_code"] or f["new_name"] or f["old_name"])

d1, d2 = {s: parse_sheet(wb1[s]) for s in wb1.sheetnames}, \
         {s: parse_sheet(wb2[s]) for s in wb2.sheetnames}
for s in d1:
    k1, k2 = {keyf(f): f for f in d1[s]}, {keyf(f): f for f in d2[s]}
    added = [k1[k] for k in k1 if k not in k2]   # 0601 新增
    removed = [k2[k] for k in k2 if k not in k1] # 0601 删除
    changed = [(k1[k], k2[k], attr) for k in k1 if k in k2
               for attr in ["new_req","new_fix","map_type","map_rule"]
               if k1[k][attr] != k2[k][attr]]
```

**重点关注**：必填标记 `Y`/`X`/`√` 在不同版本里写法不同（语义相同），但仍是有效 diff 标记，可纳入变更报告。

**key 函数必须 4 级 fallback**：

```python
def keyf(f):
    return (f["section"], f["new_code"] or f["old_code"] or f["new_name"] or f["old_name"])
```

**为什么 4 级**：
- `new_code` 主 key（大多数情况）
- `old_code` 备用（部分字段只有老平台列代码）
- `new_name` 备用（启停接口部分行无新列代码只有新字段名）
- `old_name` 最后兜底

**反面例子**：0602 普通单委托 `CLI_ORDER_NO→ext_ord_id` 改为 `CLI_ORDER_NO→client_order_sn`。如果只用 `new_code or old_code`：
- 旧 key = `("in", "ext_ord_id")`
- 新 key = `("in", "client_order_sn")`
- 两个 key 不同 → diff 显示"remove ext_ord_id, add client_order_sn"（同一字段被误判为 remove+add）

改用 4 级 fallback 后（旧 `ext_ord_id` / 新 `client_order_sn` 都属于 `CLI_ORDER_NO` 的 `new_name`/value 不同的两行），key 仍然不同——**这其实不是 key 的问题**。真正的"字段改名"识别需要看 `(section, new_name)` 或 `(section, old_name)` 作 secondary key。详见 `references/version-bump-and-rebuild-strategy.md` 中"0602 子委托查询 R5 的 R/S 第二映射组"小节。

**实用建议**：发现 `added+removed` 数量 = 1 且同 `old_code` 时，**判定为 rename 而非 add/remove**——把这两行在 diff 报告里合并显示为"`{old_name}→{new_name}` 改名"。

**0602 普通单委托真实案例**：
```python
added = [{"section":"in","new_name":"自定义编号","new_code":"client_order_sn","old_code":"CLI_ORDER_NO",...}]
removed = [{"section":"in","new_name":"外部订单编号","new_code":"ext_ord_id","old_code":"CLI_ORDER_NO",...}]
# 两者 old_code 都是 CLI_ORDER_NO → rename，不是 add+remove
```

### 5.1 生成"数据落库"验证用例（2026-06 新增）

**业务背景**：接口文档的"关联表"段（如 R2 单元格写"关联表: strategy_order"）说明 SES 响应会写入到具体业务表。手工测试用例除"出参映射"SES→KCOS 用例外，还应**专门验证出参字段能正确写入 strategy_xxx 表**。

**SQL 表字段提取**（从 KSMP 流水线 / KSMP 模板拿 DDL）：

```python
import re
def extract_table(sql_path, table_name):
    """从 CREATE TABLE 块提取所有字段名（小写）"""
    with open(sql_path, "r", encoding="utf-8", errors="ignore") as f:
        content = f.read()
    pattern = rf"CREATE\s+TABLE\s+(?:IF\s+NOT\s+EXISTS\s+)?`?{table_name}`?\s*\((.*?)\)\s*(?:ENGINE|;)"
    m = re.search(pattern, content, re.IGNORECASE | re.DOTALL)
    if not m: return set()
    body = m.group(1)
    fields = set()
    for line in body.split("\n"):
        line = line.strip().rstrip(",").strip()
        if not line: continue
        if line.startswith(("PRIMARY KEY", "KEY ", "INDEX ")): continue
        m2 = re.match(r"`?(\w+)`?", line)
        if m2: fields.add(m2.group(1).lower())
    return fields

# 三个常用表
table_fields = {t: extract_table(sql_path, t) for t in
    ["strategy_order", "strategy_entity", "strategy_execution"]}
```

**判定"落库字段"**：出参的 `new_code.lower() in table_fields[table]` 即为可落库。

```python
db_fields = [f for f in out_data[s][1] if f["new_code"].lower() in table_fields.get(table, set())]
```

**生成"数据落库"用例组**（追加到 sheet 末尾）：

```python
HEADER = ["目录层级", "用例名称", "用例类型", "关联需求编号", "作者", "优先级",
          "步骤名", "前置条件", "执行步骤", "预期结果", "描述"]
PRECONDITION_DB = ("1. MaCliApiTest测试环境就绪\n2. 适配器服务已部署并配置分支路由\n"
                   "3. SES侧接口可用\n4. MySQL数据库连接可用，可访问ksmp_ses库")
DB_VERIFY_STEP = ("1. 构造KCOS {fid_old}接口请求\n"
                  "2. 传入全部入参字段的合法值\n"
                  "3. 发送请求至适配器\n"
                  "4. 适配器内部转换为SES {fid_new}接口并返回结果\n"
                  "5. 通过SQL查询 {table} 表中本次新增的记录\n"
                  "   SELECT * FROM {table} WHERE create_time >= ... AND ... LIMIT 1\n"
                  "6. 比对接口响应字段值与表记录值")

# 总览 + 逐字段
new_rows = []
new_rows.append([
    f"适配器转发/{category}/数据落库",
    f"验证SES {fid_new}→{table}表全部落库字段正确写入",
    "非自动化用例", f"{fid_old}/{fid_new}", "李海云", "P0", "步骤一", PRECONDITION_DB,
    DB_VERIFY_STEP.format(fid_old=fid_old, fid_new=fid_new, table=table),
    f"1. 适配器正确将{len(db_fields)}个SES出参字段写入{table}表\n"
    f"2. 业务提交后立即查询表，{len(db_fields)}个字段值与SES响应一致\n"
    f"3. 表记录非空（id/strategy_no/cash_acct等必填字段正确）\n"
    f"4. 落库字段覆盖：{', '.join(f['new_code'] for f in db_fields[:5])} 等",
    f"数据落库验证：共{len(db_fields)}个字段可写入{table}表"
])
for f in db_fields:
    new_rows.append([
        f"适配器转发/{category}/数据落库",
        f"验证{f['new_name']}({f['new_fix']})→{table}.{f['new_code']}",
        "非自动化用例", f"{fid_old}/{fid_new}", "李海云", "P1", "步骤一", PRECONDITION_DB,
        f"1. 构造KCOS {fid_old}接口请求\n2. 发送请求至适配器\n3. 适配器调用SES {fid_new}接口\n"
        f"4. SQL查询: SELECT {f['new_code']} FROM {table} WHERE ... LIMIT 1",
        f"1. {table}表的{f['new_code']}列值与SES响应字段{f['new_name']}(FIX={f['new_fix']})一致\n"
        f"2. 字段类型/长度匹配表结构\n"
        f"3. 转换规则: {f['rule'] or '直接映射'}",
        f"落库字段：{table}.{f['new_code']} ← SES.{f['new_name']}(FIX={f['new_fix']})"
    ])
# 追加到 sheet 末尾
for r_idx, r in enumerate(new_rows, ws.max_row + 1):
    for c_idx, v in enumerate(r, 1):
        ws.cell(r_idx, c_idx).value = v
```

**给原"出参映射"用例的预期结果追加落库说明**（不改原用例结构，只追加一句）：

```python
for r in range(2, ws.max_row + 1):
    cat = ws.cell(r, 1).value or ""
    name = ws.cell(r, 2).value or ""
    if "出参映射" not in str(cat) or "数据落库" in str(cat): continue
    expect = ws.cell(r, 10).value or ""
    if "全部出参" in str(name):  # 总览用例
        line3 = f"\n3. 业务提交后{len(db_fields)}个落库字段应写入{table}表"
        if line3 not in expect:
            ws.cell(r, 10).value = expect + line3
    else:  # 逐字段用例（命名格式 "X→Y"）
        m = re.search(r"→(\w+)→(\w+)\s*\[", str(name))
        if m:
            new_field = m.group(2)
            match = [f for f in out_fields if f["new_code"] == new_field]
            if match and match[0]["new_code"].lower() in fset:
                suffix = f"\n4. 字段值应写入{table}表的{match[0]['new_code']}列"
                if suffix not in expect:
                    ws.cell(r, 10).value = expect + suffix
```

**预期产出**：8 个转发接口共 219 条落库用例（1 总览 + N 字段 per sheet）。

**"全部字段映射"用例的数字要更新**：补完入参段后，R2 那条"0个入参字段"要改成实际数：

```python
# 找出 sheet 里"全部字段映射"那条
for r in range(2, ws.max_row + 1):
    name = ws.cell(r, 2).value or ""
    if "全部字段" in str(name) and "映射转发" in str(name):
        expect = ws.cell(r, 10).value or ""
        m = re.search(r"(\d+)\s*个入参", str(expect))
        if m:
            actual = int(m.group(1))
            cnt = sum(1 for rr in range(2, ws.max_row+1)
                      if "入参映射" in str(ws.cell(rr,1).value or "")
                      and "全部字段" not in str(ws.cell(rr,2).value or "")
                      and "无映射字段" not in str(ws.cell(rr,2).value or ""))
            if cnt != actual:
                ws.cell(r, 10).value = expect.replace(f"{actual}个入参", f"{cnt}个入参")
        break
```

### 5.1.1 合并版布局（出参映射+落库合并为一条用例 — 2026-06 落地）

**用户偏好**（明示）：把"出参映射"段和"数据落库"段**合并成一条用例**——既验证 SES→KCOS 字段映射，也验证字段值是否正确写入 strategy_xxx 表。**不要**拆成两段重复的"逐字段"用例。

**好处**：
- 测试人员一条用例做完端到端验证
- 减少重复用例（合并前 8 个 sheet 共有 194 条出参 + 211 条落库 = 405 条；合并后出参段 396 条左右即可）
- 用例命名统一为 `验证SES.{新字段名}(FIX=xxx)→{表名}.{列名}`，表名可见

**合并版用例命名规范**：

```
{接口中文名}/出参映射/
├── 验证SES {fid_new}→{table}表全部落库字段正确写入(出参映射+落库合并验证)   ← P0 总览
├── 验证SES.{新字段名}(FIX={新FIX})→{table}.{新列名}                            ← P1 落库字段
├── 验证SES.{新字段名}(FIX={新FIX})→(无落库)                                    ← P1 非落库字段
└── 验证N个SES出参字段按字典规则正确转换                                        ← P1 字典转换(合并)
```

**P1 单条用例的完整 schema**（落库字段）：

```python
ws.cell(row, 2).value = f"验证SES.{new_name}(FIX={new_fix})→{table}.{new_code}"
ws.cell(row, 9).value = (f"1. 调用SES {fid_new}接口获取响应\n"
                       f"2. 适配器反向转换为KCOS {fid_old}格式\n"
                       f"3. SQL: SELECT {new_code} FROM {table} WHERE ... LIMIT 1")
ws.cell(row, 10).value = (f"1. 适配器正确将 SES 字段 {new_name}(FIX={new_fix}) 映射到 KCOS {fid_old}\n"
                        f"2. {table}表的{new_code}列值与SES响应字段{new_name}一致\n"
                        f"3. 字段类型/长度匹配表结构"
                        + (f"\n4. 转换规则: {rule}" if rule else ""))
ws.cell(row, 11).value = f"映射+落库:{table}.{new_code} ← SES.{new_name}(FIX={new_fix})" + (f" | 规则:{rule}" if rule else "")
```

**P1 单条用例的完整 schema**（非落库字段 — 表里无对应列）：

```python
ws.cell(row, 2).value = f"验证SES.{new_name}(FIX={new_fix})→(无落库)"
ws.cell(row, 9).value = (f"1. 调用SES {fid_new}接口获取响应\n"
                       f"2. 适配器反向转换为KCOS {fid_old}格式")
ws.cell(row, 10).value = (f"1. 适配器正确将 SES 字段 {new_name}(FIX={new_fix}) 映射到 KCOS {fid_old}\n"
                        f"2. 该字段在{table}表中无对应列(仅作为出参传递,不落库)"
                        + (f"\n3. 转换规则: {rule}" if rule else ""))
ws.cell(row, 11).value = f"映射:{new_name}({new_fix}) 不落库" + (f" | 规则:{rule}" if rule else "")
```

**整 sheet 重建的合并版算法**（一行代码核心）：

```python
# 重写"出参段"为合并版(只覆盖 out_start..out_end,保留"分支路由"段)
if out_start is not None:
    for r in range(out_end, out_start - 1, -1): ws.delete_rows(r, 1)
    new_out_rows = []
    # P0 总览
    new_out_rows.append([..., f"验证SES {fid_new}→{table}表全部落库字段正确写入(出参映射+落库合并验证)", ...])
    # P1 逐字段(合并映射+落库)
    for p in out_params:
        in_table = p["new_code"].lower() in fset
        if in_table:
            title = f"验证SES.{p['new_name']}(FIX={p['new_fix']})→{table}.{p['new_code']}"
            desc  = f"映射+落库:{table}.{p['new_code']} ← SES.{p['new_name']}(FIX={p['new_fix']})"
        else:
            title = f"验证SES.{p['new_name']}(FIX={p['new_fix']})→(无落库)"
            desc  = f"映射:{p['new_name']}({p['new_fix']}) 不落库"
        new_out_rows.append([..., title, ..., step, expect, desc])
    # P1 字典转换
    new_out_rows.append([..., f"验证N个SES出参字段按字典规则正确转换", ...])
    # 备份并恢复"分支路由"段
    route_rows = [[ws.cell(r, c).value for c in range(1, ws.max_column+1)]
                  for r in range(route_start, route_end+1)] if route_start else []
    # 写入新行
    for i, r_data in enumerate(new_out_rows):
        for c_idx, v in enumerate(r_data, 1):
            if v is not None: ws.cell(out_start + i, c_idx).value = v
    # 把"分支路由"段追加在最后
    for i, r_data in enumerate(route_rows):
        for c_idx, v in enumerate(r_data, 1):
            if v is not None: ws.cell(out_start + len(new_out_rows) + i, c_idx).value = v
```

**关键陷阱——重写时不要丢失"分支路由"段**：
- 原顺序：入参段 → 出参段 → **分支路由段** → 数据落库段
- 合并后：入参段 → 合并版出参段 → **分支路由段**(保留)
- `del wb[s]; create_sheet(s)` 重建会丢失分支路由 → 必须在删除前备份
- `for r in range(out_end, out_start-1, -1): ws.delete_rows(r, 1)` 只删出参段，**不**影响后续行号

**合并版 vs 分开版的对比**（0604 文档基线）：

| sheet | 合并版(出参+落库) | 分开版(出参+落库) | 减少 |
|-------|------------------|-------------------|------|
| 条件单委托 | 35 | 18+21=39 | 4 |
| 普通单委托 | 35 | 20+19=39 | 4 |
| 普通单撤单 | 19 | 7+8=15 | -4 |
| 策略启停 | 6 | 7+3=10 | 4 |
| 委托查询 | 80 | 39+48=87 | 7 |
| 委托查询(SES侧) | 86 | 37+39=76 | -10 |
| 成交查询 | 31 | 28+36=64 | 33 |
| 子委托查询 | 59 | 38+37=75 | 16 |
| **合计** | **351** | **194+211=405** | **54** |

**最终推荐**：用合并版（节省 13% 用例数 + 一条用例做完端到端）。

### 5.2 生成修正版手工测试用例 xlsx（基线模板）

**手工 xlsx 模板结构**（11 列）：
```
目录层级 | 用例名称 | 用例类型 | 关联需求编号 | 作者 | 优先级 |
步骤名   | 前置条件 | 执行步骤 | 预期结果    | 描述
```

**用例分类**（每个接口 sheet 必含）：
- 入参映射总览 P0（1 条）
- 每个有映射字段 1 条 P1（"验证X(FIX)→Y(FIX)"）
- 无映射字段过滤 P2（合并为 1 条）
- 出参映射总览 P0 + 每个出参字段 1 条 P1
- 字典转换 P1（合并为 1 条）
- 分支路由 P0（合并为 1 条）

**生成模板**：

```python
HEADER = ["目录层级", "用例名称", "用例类型", "关联需求编号", "作者", "优先级",
          "步骤名", "前置条件", "执行步骤", "预期结果", "描述"]
PRECONDITION = "1. MaCliApiTest测试环境就绪\n2. 适配器服务已部署..."

def case_row(cat, name, fid_old, fid_new, step, expect, desc, pri="P1"):
    return [cat, name, "非自动化用例", f"{fid_old}/{fid_new}", "李海云", pri,
            "步骤一", PRECONDITION, step, expect, desc]

# 清空 sheet 后重建（不能 ws.cell 直接覆盖——会留下空行/旧样式引用）
if sheet_name in wb.sheetnames:
    del wb[sheet_name]
ws = wb.create_sheet(sheet_name, index=原位置)

# 写表头
for c, v in enumerate(HEADER, 1): ws.cell(1, c).value = v
# 写用例
for r_idx, r in enumerate(rows, 2):
    for c_idx, v in enumerate(r, 1): ws.cell(r_idx, c_idx).value = v

wb.save(new_path)
```

**陷阱**：
- `del wb[sheet_name]` + `create_sheet(name, index=N)` 才能保持原 sheet 顺序
- 不要在旧 xlsx 上追加 sheet——会携带已损坏的样式引用

## 常见陷阱

### 1. shutil.move 在 Windows 上跨盘失败

```python
# ❌ 失败: 当 in_path 和 out_path 在不同盘符
shutil.move(tmp, in_path)
# FileExistsError: 当文件已存在时，无法创建该文件

# ✅ 正确: 先删原文件再 move
if os.path.exists(in_path): os.remove(in_path)
shutil.move(tmp, in_path)
```

### 2. openpyxl 解析整数 vs 字符串

xlsx 中数字列的单元格 `value` 可能是 `int` 而非 `str`：

```python
# 错
new_req = str(ws.cell(r, 10).value or "").strip()

# 对——但要小心必输标记 'Y'/'X'/'√' 是字符串
# 0528 写 'Y'，0601 改 '√'，openpyxl 读出来都是 str
# 数字 10025（FIX域）则可能读为 int
```

### 3. execute_code 沙箱变量隔离

`execute_code` 每次新进程，变量不保留（详见 `xml-rf-test-generation` 陷阱 #18）。本 skill 的所有脚本必须**自包含**——每段 `execute_code` 内重新 import + 重新解析 xlsx。

### 4. 新版本 vs 老版本：不要相信"全 PASS"

修复 styles.xml 后 openpyxl 能读出数据 ≠ 数据无错。修复后**抽样校验**几行内容是否与原文件一致（可对比行数、关键字段值）。

### 5. 用户偏好：问题修复优先于分析报告

收到"对比差异，补充修正"类需求时，**先做差异分析直接给方案**，不要先问"您希望如何处理"——用户偏好见 memory：列出问题后直接问"是否需要我处理"。

### 6. execute_code 内 f-string 里的双引号陷阱

`execute_code` 沙箱中，`print(f"...{x}个...")` 看起来是中文双引号 `""`，但实际写到 Python 源时仍是 ASCII `"`，导致 f-string 被切断。表现：明明"全是中文"却报 `SyntaxError: invalid syntax. Perhaps you forgot a comma?`。

**修复**：把外层换成单引号 + 内部 f-string，或把内容里的双引号转单引号。

```python
# ❌ 触发 SyntaxError
print(f"已修复"{fixed}"处数字")

# ✅ 正确
print(f"已修复 {fixed} 处数字")

# ✅ 或用单引号包外层
print(f'已修复"{fixed}"处数字')
```

## 输出文件结构

```
<project_root>/
├── 手工测试用例_<日期>.xlsx       ← 新生成的修正版
├── 原手工测试用例.xlsx            ← 保留不动
├── 原手工测试用例.xlsx.bak        ← 修复前的备份（注意 openpyxl 不认 .bak）
└── 接口转换_<日期>.xlsx          ← 接口映射源数据
```

## 已知文件锁问题

Windows 上 xlsx 被 Excel 打开时，本地脚本无法直接修改。
- **方案 A**：复制为临时文件 `*_临时.xlsx` 操作（推荐）
- **方案 B**：让用户先关 Excel
- **方案 C**：用 LibreOffice 头less 模式重写（不推荐，环境依赖）

## 参考

- `references/etf-biz-knowledge.md` — ETF业务类型/STK_BIZ代码映射/网下认购募集期限制/接口funcid/bex映射表（测试用例设计必读）
- `references/zjcf-interface-mapping-xlsx-schema.md` — 中金财富 8-sheet 接口转换 xlsx 完整 schema + 各接口字段差异示例（含 0601→0602 变更）
- `references/manual-test-case-template.md` — 11 列手工测试用例 xlsx 模板 + 各 sheet 必含用例清单
- `references/styles-xml-repair-evolution.md` — styles.xml 修复 v1→v4 演进过程
- `references/strategy-table-落库-verify-pattern.md` — 验证 SES 出参字段写入 strategy_xxx 表的"数据落库"用例生成模式（含 8 接口 → 3 业务表 映射表）
- `references/version-bump-and-rebuild-strategy.md` — 版本号管理（copy + 双写）、整 sheet 重建 vs in-place 编辑决策表、跨版本发现错号的批量修正、0602 子委托查询全 sheet 重建工作流
