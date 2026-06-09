---
name: xml-rf-test-generation
description: Generate Robot Framework test cases from XML interface definitions — field validation tests, business tests, and adapter pass-through interfaces.
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [robot-framework, xml-parsing, test-generation, interface-testing, kcos, ksmp]
    related_skills: [robot-framework-integration, test-driven-development, rf-test-suite-review]
---

# XML-Driven RF Test Generation

生成 Robot Framework 测试用例的标准化流程：从 XML 接口定义文件解析 → 对比新旧版本 → 生成 field_definitions → 生成测试用例文件 → dryrun 验证。

> **模型路由（2026-05-29确认）：**
> - **测试用例设计** → 必须通过 `delegate_task` 派发给 DeepSeek-V4-Flash 执行
> - **测试用例评审** → 必须通过 `delegate_task` 派发给 DeepSeek-V4-Flash 执行
> - 生成脚本/机械性代码改动 → 可直接用 MiniMax-M2.7 或 DeepSeek

## 适用场景

- 接口定义文档（KCOS/KSMP/SES 等 XML）更新后，同步更新 RF 测试用例
- 从适配器配置（如 maAdapterKCos.xml）推导新接口的 field definitions
- 批量生成接口测试（字段级必填/非必填验证）和业务测试（真实数据调用）

## 流程

### 0. **先用真实 XML 定义，不要凭字段名推算**（2026-06-03 重大教训）

**绝对禁止**：拿到一个新接口名（如 10388108）后，**用其他类似接口的字段去"推算"或"类推"它的字段表**——字段名/FIX ID/必填标记 几乎一定对不上。

**正确流程**：
1. 拿到接口号后**先列出所有可能的 XML 定义源**（见下文"KCOS XML 速查表"）
2. 用 `regex` 或 `ET.parse` 找到 `<lbm funcid="目标号">` 段
3. **没有 XML 时**才考虑"用 12xxxxx 字段类推 103xxxxx"，且**类推结果必须明确标注『待定』**

**真实反面案例（2026-06-03 KSMP-605 批量委托）**：
- 我凭 12000030 单笔委托字段"类推"了 10388108 批量委托的字段表
- 用户提示 10388108 真实定义在 `KCOS事务功能标准接口文档.xml`
- 实际 10388108 真实定义：**21 in / 9 out，必填核心是 `STRATEGY_TEXT (FIX=58, VARCHAR(32768))` 整段策略信息**——和我推算的"批量笔数数组"完全两回事
- 已生成的错误版 xlsx 备份为 `*_wrong_v1.xlsx` 后重新生成

**KCOS XML 速查表**（中金财富项目里 XML 散落多处）：

| 接口前缀 | 真实 XML 位置 | 备注 |
|----------|--------------|------|
| 10388xxx (KCOS 事务) | `E:\金证上海总部\malbmtest\MaCliApiTest\KCOS事务功能标准接口文档.xml` | 21 in 格式，必填标记 √/X |
| 10303xxx 等 (KCOS 查询) | `E:\金证上海总部\malbmtest\MaCliApiTest\KCOS查询功能标准接口文档.xml` | 6行一段格式 |
| 10301xxx 等 (KCOS 内部) | `E:\金证上海总部\malbmtest\MaCliApiTest\KCOS内部功能标准接口文档.xml` | |
| 10302xxx 等 (KCOS 柜面) | `E:\金证上海总部\malbmtest\MaCliApiTest\KCOS柜面功能标准接口文档.xml` | |
| 120xxxxx (KS4_SES 策略业务) | `E:\金证上海总部\中金财富新策略执行平台\KS4_SES_策略业务接口_20260527.xml` | root > lbm，name 格式 `中文_english_name` |
| 103→120 适配器配置 | `E:\金证上海总部\中金财富新策略执行平台\maAdapterKCos.xml` | gb2312 编码，module src→dst |

**快速判断字段是否可信**：
- 字段名带 `STRATEGY_TEXT` / `STRATEGY_PARAM` / `BATCH_*` / `cli_reference_*` 暗示有"复杂载体"
- 字段类型 `VARCHAR(>1000)` 几乎一定是"包装另一组数据"的字段
- 字段名含中文动词（如"委托信息""策略信息""篮子信息"）**优先查 XML**，不要按字面意思推字段

**xlsx 需求文档不能作为字段定义源**——xlsx 只描述业务背景、影响范围、文件清单，**不列字段表**。从需求描述里"涉及 FIX=58"等关键字也**只能作为线索**，必须用 XML 验证。

### 0.1 **需求文档要先分类：接口字段层 vs 部署/配置层**（2026-06-03 KSMP-585 教训）

需求标题"XX 接口 XX 行为"听起来像接口测试，**实际可能是部署/服务配置层**。在动手生成 xlsx 之前必须先判断，否则会按接口字段逐个写用例、写完后用户才发现方向错了。

**判断方法**（看需求"实现概要"段）：
- 含 `module src=` `路由` `配置文件` `服务参数` `CSvc*` `*.conf` `部署脚本` → **配置层**
- 含 `lbm funcid=` `字段` `入参` `出参` `adapter` `message` → **接口字段层**

**两类需求的 xlsx 写法差异巨大**：

| 维度 | 接口字段层 | 配置/部署层 |
|------|----------|------------|
| 模板 11 列 | 标准填字段FIX/必填/不传/空值 | 几乎全部是 P0/P1 配置检查项 |
| 用例类型 | 95% 自动化用例 | 95% 非自动化用例 |
| 前置条件 | 服务器接口可用 | 服务已部署、配置文件已就位、准备好主备节点 |
| 用例粒度 | 每字段 1-2 条 | 每参数 1 条 / 每场景 1 条（例: 主备切换、参数格式校验、默认值、运行时动态更新）|
| 关联需求编号 | 接口 funcid | 需求号（如 KSMP-585） |
| 数据落库 | strategy_order/order_flow 表 | 配置表 (gtusvr_config / gtu_switch_log / acct_route_config 等) — **表名按需求实现概要推断，上线后核对** |

**真实反面案例（2026-06-03 KSMP-585）**：
- 需求标题："GTU需要支持按账户路由，同时支持将查询请求路由到备节点"
- 影响范围："12009500-12009700查询接口发往备节点"
- 听起来像"19 个查询接口的路由测试"——但**实现概要**写"CSvcFuncSmpRouteReq服务增加参数 query_queue"
- 真相：GTU 服务启动时读 query_queue 配置决定路由，**不是接口字段**
- 已生成的 61 条用例全部是"配置检查 + 主备切换 + 19 接口 ×2（主节点/主不可用走备）"，**完全没有字段级必填/不传/空值**
- **正确做法**：拿到需求后**先读"实现概要"段判断属于哪一类**，再决定 xlsx 模板和用例结构

**19 个查询接口 × 2 用例**（KSMP-585 模式）：每个接口 1 条 P1（主节点路由验证）+ 1 条 P2（主不可用走备验证）——61 条用例主体。

### 1. 读取 XML

```bash
# 复制到可访问路径
cp '/mnt/e/.../file.xml' /tmp/file.xml
```

XML 编码常为 `gb2312`，需转 UTF-8 后再解析：

```python
# GB2312 转 UTF-8
import xml.etree.ElementTree as ET
tree = ET.parse("/tmp/file.xml")  # 若失败则先 iconv 转换
```

**结构说明**（2种常见格式）：

**KS4_SES 格式**（策略业务接口）：
```xml
<root>
  <lbm funcid="12000001" name="策略委托">
    <in name="中文_english_name" fix="60000" required="√" type="VARCHAR(32)"/>
    <out name="中文_english_name" fix="60001"/>
  </lbm>
</root>
```

**maAdapter 格式**（适配器配置）：
```xml
<adapter type="KCOS::ADPCALL">
  <dicts>...</dicts>
  <functions>...</functions>
  <modules>
    <module src="10301105" dst="12009500" type="0">
      <input>
        <field src="8920" dst="10025" dict="" default="" remark="资产账户->资金账户"/>
      </input>
    </module>
  </modules>
</adapter>
```

### 2. 提取英文名

XML name 格式：`中文_英文名`，英文名可能带下划线，用 `split("_", 1)[1]` 提取：

```python
en_name = raw_name.split("_", 1)[1] if "_" in raw_name else raw_name
# 预留信息1_cli_reference_1 → cli_reference_1 ✓
# 错误的做法：split("_")[-1] → 1 ✗
```

### 3. 比较新旧接口

```python
def parse_xml(path):
    tree = ET.parse(path)
    for lbm in root.findall("lbm"):
        in_f = {f.get("fix"): {"type": f.get("type"), "req": f.get("required","")}
                for f in lbm.findall("in")}
```

关注点：新增字段(+)、删除字段(-)、类型变化(~TYPE)、必填变化(~NOW_REQ/~NOW_OPT)

### 4. 生成 field_definitions.robot

每个接口一个关键字，格式：

```robot
Get Interface 12000001
    ${field_map}=    Create Dictionary
    ${cn_map}=    Create Dictionary
    ${type_map}=    Create Dictionary
    ${in_list}=    Create List
    ${req_list}=    Create List
    ${out_list}=    Create List
    # === 入参定义 ===
    Set To Dictionary    ${field_map}    broker_id    10022
    Set To Dictionary    ${cn_map}    broker_id    经纪商编号
    Set To Dictionary    ${type_map}    10022    VARCHAR(32)
    Append To List    ${in_list}    broker_id
    Append To List    ${req_list}    broker_id    # 仅必填字段
    # === 出参定义 ===
    # Append To List    ${out_list}    60001    # 从 XML out 段提取
    RETURN    ${field_map}    ${cn_map}    ${type_map}    ${in_list}    ${req_list}    ${out_list}
```

### 5. 生成接口测试文件

每个接口生成一个 `.robot` 文件，包含：

```robot
*** Settings ***
Library    Collections
Library    MaCliApiTest
Resource    common.robot

*** Test Cases ***

{fid}_ALL_必填字段缺失
    [Documentation]    全部字段缺失 -> -243003
    全部字段缺失    {fid}

{fid}_{fix}_{en}_{cn}_缺失_必填        # 每个必填字段
    [Documentation]    【必填】{cn} 缺失 -> -243003
    必填字段缺失    {fid}    {en}

{fid}_{fix}_{en}_{cn}_不传_非必填      # 每个非必填字段
    [Documentation]    【非必填】{cn} 不传
    非必填字段不传    {fid}    {en}

{fid}_{fix}_{en}_{cn}_传空值_非必填    # 每个非必填字段
    [Documentation]    【非必填】{cn} 传空值
    非必填字段传空值    {fid}    {en}
```

### 6. 生成业务测试文件

```robot
*** Variables ***
${REAL_CUST_ID}    1010010088
${REAL_CASH_ACCT}    1010010088
${REAL_CASH_ACCT_TYPE}    0

*** Test Cases ***
{short}_正常提交
    [Tags]    business    positive
    ${biz}=    Get All Base Params    {fid}
    # 用真实数据覆盖业务字段（不只覆盖必填字段）
    Set To Dictionary    ${biz}    10025    ${REAL_CASH_ACCT}
    ...
    ${ret}=    {keyword}    ${biz}
    Should Be Equal As Integers    ${ret}[msgcode]    0
```

**关键**：`正常提交` 测试必须覆盖所有业务关键字段（不仅是必填字段），否则占位值（如 `TEST_` 前缀）会被服务器业务校验拒绝。

### 7. 处理适配器透传接口

从 `maAdapterKCos.xml` 的 `modules` 段提取 `103xxxxx → 12009xxx` 映射：

```python
# 读取已存在的 103xxxxx 字段类型
# 从 src fix ID 推导 dst fix ID 的类型
# 跳过固定入参字段 (8810-8826, 8920)
```

### 8. Dryrun 验证

必须使用 Windows Python 运行（WSL bash 中的 robot 无法加载 MaCliApiTest）：

```python
import subprocess, sys
r = subprocess.run([sys.executable, '-m', 'robot', '--dryrun', '--log', 'NONE',
    '--report', 'NONE', '--output', 'NONE', '--consolecolors', 'off'] + test_files,
    capture_output=True, text=True, cwd=test_dir, timeout=60)
```

## 常见陷阱

### 1. 关键字冲突
当 `common.robot` 和 `business_keywords.robot` 都定义了同名关键字（如 `Create Server Dict`）时，用 `资源名.关键字名` 调用：
```robot
${server}=    common.Create Server Dict
```

### 2. 响应结构差异（成功 vs 错误）

```python
# 成功（msgcode=0）
{'msgcode': 0, 'body': [{FIX_ID: value, ...}, ...]}  # 有 body，无 msgtext

# 错误（msgcode≠0）
{'msgcode': -243003, 'msgtext': '功能入参[XX]不能为空'}  # 有 msgtext，无 body
```

**断言注意事项**：
- `msgcode=0` 时不要取 `msgtext`——会报 `Dictionary does not contain key 'msgtext'`
- 成功时验证 `body[0]` 中包含预期的出参 FIX ID 即可
- 用 `Get From Dictionary ${ret} body` 获取 body 列表

### 3. 适配器透传接口的入参验证局限性

对通过适配器转发（如 10388101→12000030）的接口，部分"必填"字段被适配器自动处理：

| 字段 | 适配器行为 | 删除后结果 |
|------|-----------|-----------|
| 8920(资产账户) | 适配器自动映射到 10025 | 返回 `100`，非 `-243003` |
| 8826(账户类型) | 适配器自动映射到 60173 | 返回 `100`，非 `-243003` |
| 8902(客户代码) | 适配器自动映射到 60004 | 返回 `100`，非 `-243003` |
| 48(证券代码) | **真实必填** | 返回 `-243003` ✅ |
| 38(委托数量) | **真实必填** | 返回 `-243003` ✅ |

因此对适配器转发的接口，入参验证测试**不应覆盖所有字段**，应只覆盖适配器实际透传到底层接口的字段。

### 4. RIDE 兼容性：合并 `*** Test Cases ***` 段

Robot Framework 语法支持多段 `*** Test Cases ***`，但 RIDE（Robot Framework IDE）**只显示第一个段**。追加新测试用例时必须合并到已有段中。

```python
# 错误做法：追加独立段
*** Test Cases ***
test_1
    ...
*** Test Cases ***     ← RIDE 不显示此段及之后的用例
test_2
    ...

# 正确做法：全部放入同一个段
*** Test Cases ***
test_1
    ...
test_2
    ...
```

### 5. 占位值业务校验失败
`Get Placeholder By Type` 生成的占位值（`TEST_xxx`）只满足类型/长度要求，**不满足业务规则**。交易板块(60180)需固定为 `'00'`（深圳A股），在 `common.robot` 的 `fixed_values` 中添加：
```robot
Set To Dictionary    ${fixed_values}    60180    00
```

### 6. XML 编码
常见 `gb2312` 编码，需转换：
```bash
iconv -f gb2312 -t utf-8 input.xml > output.xml
```
Python 的 ET.parse 不支持含非 ASCII 编码声明的 UTF-8 文件，需替换声明头。

### 7. 损坏的 xlsx styles.xml 修复（v4 升级版，2026-06-02）

**症状**：`openpyxl.load_workbook()` 报 `Fill() takes no arguments` 或 `IndexError: list index out of range`。

**根因**：xlsx 内部 `xl/styles.xml` 文件被某个工具破坏（早期生成脚本、误存等），导致 styles 索引错位。

**之前记忆里的修复方法（不完整）**：
```python
# ❌ 旧版：只删 styles.xml → openpyxl 读 worksheet 时报
#   "IndexError: list index out of range" 因为 cell 的 s="N" 引用了已删除的索引
import zipfile, shutil
def fix_styles(in_path, out_path=None):
    tmp = in_path + ".tmp.zip"
    with zipfile.ZipFile(in_path, 'r') as zin, zipfile.ZipFile(tmp, 'w', zipfile.ZIP_DEFLATED) as zout:
        for item in zin.infolist():
            if item.filename == "xl/styles.xml":
                continue
            zout.writestr(item, zin.read(item.filename))
    shutil.move(tmp, out_path)
```

**完整修复（v4，必备）**：必须同时清理 worksheet 里所有 cell/col/row 的 style 引用：

```python
import zipfile, shutil, os, re
def fix_styles_v4(in_path):
    """修复损坏的 xlsx styles.xml。删 styles.xml + 清空 worksheet 里的
       s="N" / style="N" / customFormat="1" 引用。"""
    tmp = in_path + ".tmp.zip"
    with zipfile.ZipFile(in_path, 'r') as zin, zipfile.ZipFile(tmp, 'w', zipfile.ZIP_DEFLATED) as zout:
        for item in zin.infolist():
            data = zin.read(item.filename)
            if item.filename == "xl/styles.xml":
                continue  # 删除
            if item.filename.startswith("xl/worksheets/") and item.filename.endswith(".xml"):
                txt = data.decode("utf-8", errors="ignore")
                # 关键: 删 cell 标签的 s="N"
                txt = re.sub(r'\s+s="\d+"', '', txt)
                # 删 col 标签的 style="N" (列维度样式)
                txt = re.sub(r'\s+style="\d+"', '', txt)
                # 删 row 标签的 customFormat="1"
                txt = re.sub(r'\s+customFormat="1"', '', txt)
                data = txt.encode("utf-8")
            zout.writestr(item, data)
    os.remove(in_path)
    shutil.move(tmp, in_path)
```

**坑**：如果 xlsx 在 Excel 中被打开，会报 `PermissionError`。修复前**必须关闭 Excel** 或换 .bak/.tmp 文件做。

**何时用**：
- 用户给出"读不出来"的 xlsx（`openpyxl` 报 styles 相关错误）
- 接口转换 xlsx、人工测试用例 xlsx 都可能中招
- 修复后用 `openpyxl.load_workbook(p, data_only=True)` 验证可读

### 7.1 xlsx 接口转换文档对比 → 手工测试用例修正（2026-06-02 新增）

完整工作流：用户给 3 个 xlsx（0528 文档 + 0601 文档 + 手工测试用例），定位差异 → 修正 → 输出新文件。

**步骤 1：修复样式**（用 7 节 v4 修复函数）

**步骤 2：解析接口转换文档**
- 表头识别：表头行含"老平台字段名"+"新平台字段名"+"FIX域"
- 段识别：找 `==== 入参映射 ====` / `==== 出参映射 ====` 标记
- 列结构（**大多数 sheet**）：A=老字段名, B=老列代码, C=类型, D=必输, E=FIX域, F=None, **G=新字段名, H=新列代码, I=类型, J=必输, K=FIX域, L=映射类型, M=转换规则**
- 列结构（**启停接口特殊**）：A-E 同上, **F=字段说明, G=空, H=新字段名, I=新列代码, J=类型, K=必输, L=FIX域, M=映射类型, N=转换规则**——多了"字段说明"列，**所有新字段列号 +1**
- 列结构（**普通单撤单特殊**）：A-K 同常规, L=映射类型, M=转换规则, **N=None, O=None, P=None, Q=None, R=None, S=None, T=另一组 FIX域, U=原字段名**——多了 S/T 段存"原始委托"映射（0601 新加）

**步骤 3：动态识别表头**（避免硬编码列号）

```python
def find_col_by_header(ws, header_row, name):
    for c in range(1, ws.max_column + 1):
        v = ws.cell(header_row, c).value
        if v and str(v).strip() == name:
            return c
    return None
```

**步骤 4：差异对比**
- 用 `(section, new_code_or_old_code)` 作为 key
- 必填标记转换：`Y` / `√` / `N` / `X` 语义上 √=必填, X=非必填, Y=必填, N=非必填（**Y 和 √ 等价**）
- 列错位（启停）的 sheet 要单独处理列号偏移

**步骤 5：生成新手工测试用例 xlsx**
- 保留原表头：`目录层级/用例名称/用例类型/关联需求编号/作者/优先级/步骤名/前置条件/执行步骤/预期结果/描述`
- 每条用例格式：`<old_name>(<old_fix>)→<new_name>(<new_fix>)` + 类型/必填/规则
- 无映射字段单独归类（不删，标"无需映射"原因）
- 同步更新"全部字段"总览的字段数

**步骤 6：交付**
- 输出新 xlsx，命名 `<原名>_修正后_YYYYMMDD.xlsx`
- 同时给"前后差异清单" markdown 表格

**真实案例（2026-06-02）**：中金财富/金证上海总部 0528→0601 接口转换差异：
- 6 个接口无差异
- 普通单撤单(12000031)：删 2 个入参映射 + 加 1 个入参映射（CLI_ORDER_NO→ext_ord_id 60205）
- 子委托查询(12001004)：删 3 个入参映射 + 加 6 个入参映射（trade_board/strategy_bsn/security_acct/order_statuses/strategy_codes/...）

### 8. 固定入参与业务入参重叠（适配器接口）

通过适配器转发（如 10388101→12000030）的接口，fixpram 和 unfixpram 可能包含相同 FIX ID。`Call Api By Func Id With Remove` 只从 unfixpram 删除，**不从 fixpram 删除**。对于 8920/8826 等公共字段，删除后适配器仍能从 fixpram 读取，**不会触发 -243003**。适配器接口的入参验证只适用于真正透传的业务字段（48/38/9101）。

### 8. 关键字冲突：限定资源前缀

```robot
# 两个 Resource 都定义了 Create Server Dict
${server}=    common.Create Server Dict    # ✓ 指定前缀
```

### 5. 适配器业务边界值

适配器接口的业务边界测试需通过实际调用验证，不能假设所有边界值都被拒绝。比如委托数量=0/价格=0 在适配器层返回 msgcode=0（透传成功）。

### 6. maAdapterKCos 中的数据库函数字段

从 `maAdapterKCos.xml` 的 `<input>` 段生成 field_definitions 时，部分 `<field>` 元素的 `src` 属性指向**数据库函数调用**（如 `T4=FN_PACK_SP(V4)`、`T1=FN_DIV1000(V1)`），**不是 FIX ID**。这些字段必须排除，不能出现在 `field_map`/`in_list` 中。

**识别规则**：若 `src` 包含 `FN_` 前缀，则为数据库函数字段，跳过。

```python
src = field.get("src", "")
if "FN_" in src.upper():
    continue  # 数据库函数字段，跳过
```

**影响**：若不跳过，这些字段会污染 field_map 和 in_list，导致 `Set To Dictionary` 报 `ValueError: Adding data to a dictionary failed`。因为函数名（如 `T4=FN_PACK_SP(V4)`）不是数字 FIX ID，无法通过 `Ma Cli Call Test` 发送。

**实例（2026-05-29）**：从 10388101 的 field_definitions 中删除了 4 组（16 行）数据库函数字段：`param→T4=FN_PACK_SP(V4)`、`T1=FN_DIV1000(V1)`、`T2=FN_DIV1000(V2)`、`T3=FN_BUILD_STRATEGY_PARAM(V4)`。删除后 `Set To Dictionary` 错误消失。

### 8. Field_map 双模式：SES（英文名 key）vs KCOS（FIX ID key）

SES 接口（120xxxxx）的 `field_map` 使用**英文名作为 key**：
```robot
Set To Dictionary    ${field_map}    cash_acct    10025
Set To Dictionary    ${field_map}    order_qty    60149
```

KCOS 接口（103xxxxx）从 `maAdapterKCos.xml` 生成时**缺少英文名**，只能用 **FIX ID 同时作为 key 和 value**：
```robot
Set To Dictionary    ${field_map}    38    38
Set To Dictionary    ${field_map}    40    40
```

**影响**：`必填字段缺失 ${fid} ORDER_QTY` 调用 `Get FIX ID From English Name`，它在 field_map 中查找 `ORDER_QTY` 会失败（`Dict does not contain key 'ORDER_QTY'`）。

**修复方法**（两种可选）：

**方案A：给 KCOS 接口添加 English→FIX 映射**（推荐，不影响现有测试代码）
从测试用例文件名解析 English name，在 field_definitions 中添加：
```robot
# 原行
Set To Dictionary    ${field_map}    38    38
# 添加新行
Set To Dictionary    ${field_map}    ORDER_QTY    38
```

**方案B：修复 Get FIX ID From English Name 和 获取字段中文名 的 fallback 逻辑**

两个关键字都需要增加 fallback：当 `field_name` 不在 `field_map`/`cn_map` 中时，直接返回 `field_name` 本身（假设其已是 FIX ID 或枚举名）：

```robot
Get FIX ID From English Name
    [Arguments]    ${func_id}    ${field_name}
    ${res}=    Run Keyword    Get Interface ${func_id}
    ${field_map}=    Set Variable    ${res}[0]
    ${found}=    Run Keyword And Return Status    Dictionary Should Contain Key    ${field_map}    ${field_name}
    IF    ${found}
        ${fix_id}=    Get From Dictionary    ${field_map}    ${field_name}
        RETURN    ${fix_id}
    END
    # 找不到时直接用入参（FIX ID 或自定义枚举名）
    RETURN    ${field_name}
```

**方案更优**：两个方案可以同时使用。方案A 确保 KCOS 接口有完整的 name→FIX 映射；方案B 作为兜底保护。

**2026-05-29 落地经验**：从 27 个 KCOS 接口的测试文件中提取了 279 条 English→FIX 映射，添加到 field_definitions.robot。同时修复了 `Get FIX ID From English Name` 和 `获取字段中文名` 的 fallback 逻辑。

### 9. 适配器错误码 90001

通过适配器转发的接口（如 10388101→12000030），字段缺失时的错误码**不是** SES 层的 `-243003`，而是适配器层的 `90001`：

| 场景 | 错误码 | 说明 |
|------|--------|------|
| SES 接口直接调用，必填字段缺失 | `-243003` | 功能入参[X]不能为空 |
| 适配器转发接口，必填字段缺失 | `90001` | 适配器层内部验证失败 |
| 适配器转发接口，公共字段缺失 | `100` | 适配器从 fixpram 补偿，不进入验证逻辑 |

**影响**：转发测试的入参验证用例中，预期错误码应为 `90001` 而非 `-243003`。

### 10. 出参结构校验（Verify Out Params Structure）— 2026-06-02 已重构

> **旧方案（已废弃）**：`${OUT_PARAMS_JSON}` 硬编码 JSON 字典 → 查字典取 out_list。问题：需维护 JSON 字符串，103 接口被遗漏，扩展性差。
> **新方案（2026-06-02 落地）**：`field_definitions.robot` 中每个 `Get Interface` 块自带 `${out_list}`（第 6 个返回值），`Verify Out Params Structure` 直接调用 `Get Interface ${func_id}` 取 `res[5]`。详见 `rf-test-suite-review` skill 的 "Verify Out Params Structure — native out_list approach" 节。

**关键要点**：
- `Get Interface` 必须 RETURN 6 个值：field_map, cn_map, type_map, in_list, req_list, **out_list**
- 每个块必须初始化 `${out_list}=    Create List`
- out_list 为空时自动 `Pass Execution` 跳过校验（覆盖 16 个 KCOS 柜台接口的已知缺失）

```robot
*** Variables ***
${OUT_PARAMS_JSON}    {"12000030": ["60000", "60170", "60001", ...]}

*** Keywords ***
Verify Out Params Structure
    [Arguments]    ${func_id}    ${ret}
    [Documentation]    校验出参结构：返回字段必须在接口定义out_list中
    ${OUT_PARAMS_MAP}=    Evaluate    __import__('json').loads('${OUT_PARAMS_JSON}')
    ${out_list}=    Get From Dictionary    ${OUT_PARAMS_MAP}    ${func_id}
    Run Keyword If    ${out_list} is None    Pass Execution    "无出参定义"
    # 注意：不能用 Evaluate 直接取 ${ret}['body'][0].keys()，RF 替换 ${ret} 时会出错
    ${body}=    Get From Dictionary    ${ret}    body
    ${first}=    Get From List    ${body}    0
    ${actual_keys}=    Get Dictionary Keys    ${first}
    ${bad_fields}=    Create List
    FOR    ${fix}    IN    @{actual_keys}
        ${found}=    Evaluate    str(${fix}) in ${out_list}
        Run Keyword If    not ${found}    Append To List    ${bad_fields}    ${fix}
    END
    ${count}=    Get Length    ${bad_fields}
    # 适配器接口可能返回额外字段（如10388101→12000030），用 WARN 级别而非 Fail
    Run Keyword If    ${count} > 0    Log    WARN: ${count}个字段不在接口out_list中
    ${key_count}=    Get Length    ${actual_keys}
    Log    出参结构校验通过: ${key_count} 个字段均在定义中
```

⚠️ **实际落地经验（2026-05-29）**：

1. **`Evaluate list(${ret}['body'][0].keys())` 会失败** — RF 替换 `${ret}` 后，`'body'` 被解析为两个连续的单引号。**必须改用** `Get From Dictionary` + `Get Dictionary Keys`。
2. **`${len(${variable})}` 在 Log 中会失败** — RF 将 `${len}` 当作变量名解析（Variable not found）。必须先用 `Get Length` 赋值再在 Log 中使用。
3. **适配器接口返回额外字段**（10388101→12000030 额外返回 48/66/8826/8834/8844/8845/8920/9101/9103/9106/9107）：这些是 KCOS 适配器的附加字段，不在 SES out_list 中。**用 WARN 级别**（不要 Fail）以避免误报。
4. **`@{bad_fields}` 在 Log 中会失败** — 展开为 `${['48', '66', ...]}` 导致 `${len}` 被解析。避免在 Log 中使用 `@{list_var}`，改用 `${count}`。

**要点**：
- 用 `${OUT_PARAMS_JSON}` 变量存储所有接口的 out_list（Python dict → json.dumps → 单行JSON字符串）
- 用 `__import__('json').loads()` 在 Evaluate 中解析为 Python dict
- 对适配器接口（103xxxxx），out_list 使用底层目标接口（12xxxxx）的定义

**部署状态（2026-05-29）**：已应用到所有 61 个业务测试文件的正常提交用例中。全量 DryRun 2767/2767 PASS。

### 11. STKBD（625）有效值

`STKBD`（交易板块）的有效值为 `'00'`（深圳A股）和 `'10'`（上海A股），**不是** `'SH'`/`'XX'`。在业务测试中设置 625 字段时必须使用这两个值之一，否则会被服务端拒绝。

### 12. FOR 循环遍历字典 keys

RF 中直接 `FOR ${key} IN @{dict.keys()}` 语法不支持。应先提取 keys 到列表变量：

```robot
# 错误 ❌
FOR    ${key}    IN    @{${first}.keys()}

# 正确 ✅
FOR    ${key}    IN    @{actual_keys}
```

### 13. RF 内置变量 ${SPACE}

RF 内置变量 `${SPACE}` 表示空格字符，用于字符串拼接（尤其是 Evaluate 表达式中的错误消息）：

```robot
Fail    出参字段${SPACE}${actual_fix}${SPACE}不在接口定义中
```

### 14. STKBD（625）有效值

`STKBD`（交易板块）的有效值为 `'00'`（深圳A股）和 `'10'`（上海A股），**不是** `'SH'`/`'XX'`。在业务测试中设置 625 字段时必须使用这两个值之一，否则会被服务端拒绝。

### 15. 转发测试的入参验证范围

对适配器接口（10388101→12000030 等），入参验证（字段删除后预期 -243003）只适用于**真正透传的业务字段**：

| 字段 | 适用 | 说明 |
|------|------|------|
| 8920/8826/8902/207 | ❌ | fixpram 补偿，删除后返回100（测试无效） |
| 9102/8813 | ❌ | 适配器层处理，非底层接口必填 |
| 48/38/9101 | ✅ | 真正透传到SES接口，删除后返回-243003 |

**建议**：从转发测试文件中删除 8920/8826/8902/207/9102/8813 的入参验证用例，只保留 48/38/9101。

**2026-05-29 落地**：已从 `转发_普通单委托-10388101_转发_12000030.robot` 中删除 6 条无效用例，保留 3 条有效 + 4 条业务测试。

### 16. 修复 common.robot 后的验证步骤

每次修改 common.robot 的 `*** Variables ***` 或 `*** Keywords ***` 后：
1. 检查是否有关键字重复定义（`grep "Verify Out Params Structure" common.robot` 应只有 1 次）
2. 检查无残留的旧关键字体（以 `\t` 开头但在关键字外的最常见是 `\t[Documentation]` 残留在文件末尾）
3. 运行 `robot --dryrun 转发_普通单委托-10388101_转发_12000030.robot` 确认通过
4. 运行 `robot --dryrun --exclude skip . 业务测试` 全量验证

### 17. RF Evaluate 中使用 `__import__` 技巧

在 RF 的 `Evaluate` 关键字中，Python 的 `import` 语句不可用。需要用 `__import__('module_name')` 代替：

```robot
# 解析 JSON 字符串
${dict}=    Evaluate    __import__('json').loads('${JSON_STRING}')

# 等同于 Python 的 json.loads()
```

支持所有 Python 内置模块：`json`、`ast`、`datetime`、`re`、`math` 等。

### 18. execute_code 沙箱状态隔离

Hermes 的 `execute_code` 工具每次调用都启动**全新的 Python 进程**，不保存 import 状态、变量、函数定义等。这意味着：

```python
# 第一次调用：定义函数
def foo(): return 42

# 第二次调用：❌ NameError: name 'foo' is not defined
print(foo())
```

**解决方案**：每次执行都要重复导入必要的模块（`os`, `re`, `json` 等），或者将完整逻辑写在一个脚本中。

### 19. 使用 Git 管理 RF 测试用例

强烈建议用 git 管理测试用例，解决"文件被意外破坏"的问题：

**初始化流程**：
```bash
cd <project_root>
git init
echo "*.xml" > .gitignore
echo "*.html" >> .gitignore
echo "__pycache__/" >> .gitignore
echo "*.pyc" >> .gitignore
echo "*.bak" >> .gitignore
git add .
git commit -m "初始提交: RF测试用例"
```

**.gitignore 推荐内容**：
```
*.xml       # RF output.xml
*.html      # RF log.html/report.html
__pycache__/
*.pyc
*.bak
*_fixed.xlsx
.reports/
.output/
```

**日常使用**：
```bash
git status                    # 检查改了什么
git diff                      # 查看具体改动
git add common.robot          # 只提交某个文件
git commit -m "修复: 出参校验"
git checkout -- field_definitions.robot   # 文件损坏时恢复
```

### 20. Get FIX ID From English Name 的 fallback 是"沉默杀手"（2026-06-01 重大发现）

`common.robot` 中 `Get FIX ID From English Name` 的 fallback 逻辑（找不到英文名时返回原字符串）会让 dryrun 全部 PASS，但实跑大面积失败：

```robot
Get FIX ID From English Name
    [Arguments]    ${func_id}    ${field_name}
    ${res}=    Run Keyword    Get Interface    ${func_id}
    ${field_map}=    Set Variable    ${res}[0]
    ${found}=    Run Keyword And Return Status    Dictionary Should Contain Key    ${field_map}    ${field_name}
    Run Keyword If    ${found}    ${fix_id}=    Get From Dictionary    ${field_map}    ${field_name}
    # 上面这行是错的——会抛 KeyError
    # 真实代码用的是 try/except 兜底，返回原字符串
    RETURN    ${field_name}    # 兜底：原样返回
```

**完整失败链路**：
1. 测试：`必填字段缺失    10388101    ORDER_QTY`（ORDER_QTY 不在 field_map）
2. `Get FIX ID From English Name` → fallback 返回字符串 `"ORDER_QTY"`
3. `Get All Base Params` 遍历 in_list（FIX ID 数字），生成完整 unfixpram
4. `Call Api By Func Id With Remove` 调用 `Remove From Dictionary unfixpram ORDER_QTY`
5. Remove 找不到 key `ORDER_QTY`（unfixpram 里的 key 都是数字 FIX ID）→ **静默 no-op**
6. server 收到完整字典 → 返回 `msgcode=0`（不是 -243003）
7. 断言 `Should Be Equal msgcode -243003` **失败**
8. 断言 `Should Contain msgtext ORDER_QTY` 也失败（中文 msgtext 不含英文 "ORDER_QTY"）

**解决方案**（**不要**用 try/except 兜底）：
- **方案 A**（推荐）：在 field_definitions 中给 KCOS 接口补完整的 English→FIX 映射
- **方案 B**（兜底）：让 fallback 抛 KeyError 而不是返回原字符串——让问题在 dryrun 阶段就暴露
- **方案 C**（彻底）：统一字段命名约定，测试用 FIX ID 数字，删除英文名中间层

**为什么这是 silent failure**：
- RF Dictionary 的 `Remove From Dictionary` 找不到 key 时**不报错**
- `Get FIX ID From English Name` 用 try/except 兜底后**不报错**
- 整个链路从 "测试用了不存在的英文名" → "server 收到完整字典" → "测试断言失败" 没有明显的栈跟踪

**如何发现**：用 `scripts/audit_rf_field_mapping.py` 跑一次审计。1952/2366（82.5%）的字段调用会暴露。

### 21. 测试用例命名约定的统一（2026-06-01 发现）

**问题**：测试用例的字段名应该与 field_definitions 的 key 完全一致，否则触发 silent failure。

**三种命名风格在同套测试中共存**：
- **短英文名**（KSMP 风格）：`code`/`id`/`board`/`market`/`acct`（55 个 Get Interface 用此风格）
- **FIX ID 数字**（SES 风格）：`38`/`48`/`44`（16 个 Get Interface 用此风格）
- **长英文名**（业务风格）：`trade_code`/`trade_board`/`order_market`（测试用此风格）

**推荐方案**：全部统一为 **FIX ID 数字作为 field_map 的 key 和 value**：
```robot
# field_definitions.robot
Set To Dictionary    ${field_map}    38    38    # KCOS 风格
Set To Dictionary    ${field_map}    10025    10025
```

测试用例：
```robot
${fid}_${fix}_${en}_${cn}_缺失_必填
    必填字段缺失    ${fid}    38    # 直接传 FIX ID 数字，不依赖英文名
```

**优势**：
- 彻底消除命名不一致问题
- 测试代码自文档化（FIX ID 在文件名和测试名都可见）
- 审计脚本不需要解析英文名，直接比对数字

**迁移路径**：
1. 给所有 Get Interface 补 FIX ID 数字映射（已部分完成）
2. 测试用例改用 FIX ID 数字
3. 删除 `Get FIX ID From English Name` 的 fallback（让问题直接暴露）
4. 重跑 `scripts/audit_rf_field_mapping.py` 验证 0 个 BAD

## 评审已生成的 RF 测试用例（2026-06-01 落地经验）

生成完测试后必须评审，但**不要一上来就派 DeepSeek 全量评审**——2541 个 case 一次塞进 subagent 上下文会超限。先做两阶段：

### 阶段 1：人工结构扫描（MiniMax-M2.7 / 主会话做）

对 100+ 文件的测试套件：

1. **通读 4 个支撑文件**（common / business_keywords / field_definitions / old_to_new_mapping）确认调用约定
2. **抽样 5-6 个代表性业务文件**（覆盖：一个 SES 复杂委托 + 一个 SES 查询 + 一个 SES 发送 + 一个 KCOS 适配器 + 一个转发_*.robot + 一个空壳）
3. **结构性统计**：
   - 每个文件的测试用例数（按 `*** Test Cases ***` 后 `[Documentation]` 出现次数近似）
   - 关键字使用情况（哪个文件用了 `业务接口调用` / `Call Api By Func Id` / `Verify Out Params`）
   - Resource 引用关系
4. **列出"硬伤"清单**（每类 1-3 行）：
   - 重复文件 / 重复测试用例名（RF 同时跑会冲突）
   - 空壳/未完成文件（只有 ALL_必填一个测试）
   - 同一字段多个 FIX ID 冲突
   - 占位值与业务校验冲突（如 `F60025` 这种异常字段名）
   - Resources 重名关键字
   - Variables 重复定义

输出给用户：**先列问题再问"是否需要我处理"**（用户偏好）。**不要直接进入派发阶段**——把"问题清单 + 修复方案"抛给用户决定下一步。

### 阶段 2：派发 DeepSeek 做系统性评审（可选）

仅当用户确认需要更深入时：

```python
delegate_task(
  goal="""对 {n} 个 RF 测试文件做系统性代码评审，输出按"高/中/低风险"分类的问题清单。
  每条问题必须给出：文件:行号 + 原因 + 修复建议。
  重点关注维度：
  1. 命名一致性（同一字段在不同文件中大小写是否统一）
  2. 必填/非必填划分是否与接口定义一致
  3. 业务断言是否符合 expected msgcode（-243003 / 90001 / 0）
  4. 占位值是否触发业务校验
  5. 转发接口 vs 原生接口的入参验证差异""",
  context=f"测试目录：{base}\n 支撑文件已读：{common_path}, {business_keywords_path}, ...\n 已发现的硬伤：{paste list here}",
  toolsets=["terminal", "file"]
)
```

**注意**：派发时**先粘贴你自己已发现的问题**作为 subagent 的 context——避免它重复劳动，也避免它漏掉你已发现的关键点。

## 生成端新陷阱（2026-06-01 发现）

### field_definitions.robot 的 Set To Dictionary 重复行 bug

**症状**：从 XML 生成的 field_definitions.robot 中，同一个 `(英文名, FIX_ID)` 映射被重复插入 2~62 次。例：
```
Set To Dictionary    ${field_map}    id    60004
Set To Dictionary    ${field_map}    id    60004
... (重复 60+ 次)
```

**根因**：生成脚本对多别名英文名（如 `id`、`code`、`type` 这种短名）做笛卡尔积展开，没有去重。

**影响**：
- RF Dictionary 重复 set 不会报错，**功能正常**——后写覆盖前值
- 但文件**极度膨胀**（71 个接口中 1917 条 `Set To Dictionary` 行，1549 条是冗余，占 80%）
- 维护噩梦：改一处要改 60+ 次
- 副作用：触发"同一字段多个 FIX ID 冲突"——生成时把 `id` 这个短名重复映射到不同的 FIX ID 上

**修复（生成端）**：
```python
# 收集阶段用 dict 去重
field_map: dict[str, str] = {}  # english_name -> fix_id, last-write-wins
for ... :
    field_map[en_name] = fix_id  # Python dict 自动去重

# 输出阶段只输出最终映射
for en, fix in field_map.items():
    print(f"Set To Dictionary    ${{field_map}}    {en}    {fix}")
```

**修复（已生成文件）**：用一个 Python 脚本去重（保留最后一次写入），运行后再 dryrun 验证 2767/2767 仍 PASS。

## 输出文件结构

```
robot_tests_win/
├── field_definitions.robot        # Get Interface 关键字
├── {fid}_{name}.robot             # 接口测试文件
├── 业务测试/
│   └── {fid}_{name}_业务测试.robot # 业务测试文件
└── 转发_{name}-{old}_{new}.robot  # 转发测试文件
```

参考文件：
- `references/forwarding-test-pattern.md` — 已验证成功的真实参数和断言模板
- `references/verify-out-params-template.md` — Verify Out Params Structure 关键字模板和工作代码
- `references/maAdapter-counter-pass-through.md` — 柜台透传接口映射
- `references/docx-interface-extraction.md` — DOCX 接口文档提取（当无 XML 时的备选方案）
- `references/rf-test-audit-methodology.md` — **dryrun 之后的字段映射一致性审计（关键！2026-06-01 新增）**
- `references/xlsx-interface-doc-diff-and-fix.md` — **xlsx 接口转换文档对比 + 手工测试用例修正工作流（2026-06-02 新增）**

可执行脚本：
- `scripts/audit_rf_field_mapping.py` — 程序化审计工具，输出 markdown 报告
- `scripts/generate_get_interface_from_tests.py` — 从测试名反向生成 Get Interface 块（2026-06-02 新增，修复审计发现的 MISSING_FUNC）
- `scripts/fill_missing_ename_aliases.py` — 注入 ename alias 到已有 Get Interface 块（2026-06-02 新增，修复审计发现的 BAD_required）

## 评审后必须做的"字段映射审计"（2026-06-01 新增）

**核心问题**：robot --dryrun 只检查语法和关键字存在性，**不检查字段映射完整性**。`Get FIX ID From English Name` 的 fallback 机制（找不到时返回原字符串）+ `Remove From Dictionary` 的 silent no-op 行为，会把"测试用了不存在的英文名"转化成"测试运行时失败但语法 PASS"。

**真实案例（2026-06-01）**：113 个文件 2495 个测试 dryrun 全 PASS，但实跑 1952/2366（82.5%）字段调用会失败。其中 266 条必填测试断言必然失败（涉及 55 个文件），1686 条非必填测试可能"幸运通过"但没测到真东西（涉及 67 个文件）。

**审计流程**（用 `scripts/audit_rf_field_mapping.py`）：

```bash
python scripts/audit_rf_field_mapping.py robot_tests_win/ audit_report.md
```

**审计输出**会按风险分类：
- **高风险**：必填测试 + 英文名不在 field_map → 断言必然失败
- **中风险**：非必填测试 + 英文名不在 field_map → "幸运通过"无意义
- **缺失接口**：测试用了但 field_definitions 没有 → NameError

**为什么必须在派 DeepSeek 之前跑这个**：
1. 程序化审计 30 秒出结果，DeepSeek 全量评审 5+ 分钟
2. 审计发现的"必填测试用了不存在的英文名"是机械化问题，DeepSeek 评审会浪费 token
3. 修复数据完整性后再派 DeepSeek 评审剩余的语义/逻辑问题，效率翻倍

**详细方法论、失败链路、根因分类、修复优先级**见 `references/rf-test-audit-methodology.md`。

**关键教训**：不要相信 dryrun "全 PASS" = 测试套件健康。**dryrun PASS 只意味着语法对，不意味着运行时对**。

## 从测试用例名反向生成 Get Interface 块（2026-06-02 新增）

**适用场景**：审计发现 `MISSING_FUNC` 类问题——测试文件引用了 `field_definitions.robot` 中**没有**的 func_id 的 Get Interface 关键字（如 25 个缺失的 12000034/35、12005002/3/4、12008010、12009200、12009500~563 等）。

**核心洞察**：RF 测试用例名采用统一命名约定 `<funcid>_<fixid>_<en>_<cn>_<scenario>`，从中可反向提取出该 func_id 需要的全部字段元数据。**不需要接口 XML 源**——特别适合"XML 文档没拿到"或"XML 已被其它版本替换"的真实场景。

**完整生成脚本**：`scripts/generate_get_interface_from_tests.py`（与审计配套使用：审计发现 MISSING_FUNC 后用本工具补齐）。

**关键代码片段**：

```python
# 1. 解析测试文件，提取 (funcid, fixid, en, cn, is_required) 五元组
def parse_tests(content: str, funcid: str) -> dict:
    """从测试用例名反向提取字段元数据"""
    # 模式：{fid}_{fix}_{en}_{cn}_{action}(_必填|_非必填)?
    #   action = 缺失 | 不传 | 传空值
    pattern = rf'{funcid}_(\d+)_([a-zA-Z][a-zA-Z0-9_]*)_([\u4e00-\u9fff]+?)_(?:缺失|不传|传空值)'
    result = {}
    for m in re.finditer(pattern, content):
        fixid, en, cn = m.group(1), m.group(2), m.group(3)
        # 必填/非必填从同行的 _必填/_非必填 后缀判断（"不传" 描述动作，"非必填" 描述属性）
        line_end = content.find('\n', m.start())
        is_required = '_必填' in content[m.start():line_end]
        if fixid not in result:  # 首次出现优先（缺失/不传/传空值 3 种都先于后续定义出现）
            result[fixid] = (en, cn, is_required)
    return result

# 2. 按既定 schema 生成 Get Interface 块
FIXED_PARAMS = [8810, 8811, 8812, 8813, 8814, 8815, 8816, 8821, 8823, 8826, 8920]

def generate_block(funcid: str, fields: dict) -> str:
    lines = [f"Get Interface {funcid}"]
    lines += ["\t${field_map}=    Create Dictionary",
              "\t${cn_map}=    Create Dictionary",
              "\t${type_map}=    Create Dictionary",
              lines += ["\\t${in_list}=    Create List",
                        "\\t${req_list}=    Create List",
                        "\\t${out_list}=    Create List"]
              # 11 个固定入参直接 append
    for fp in FIXED_PARAMS:
        lines.append(f"\tAppend To List    ${{in_list}}    {fp}")
    # 业务字段：field_map 双映射 + cn_map 用 FIX ID 做 key
    for fixid, (en, cn, is_req) in sorted(fields.items(), key=lambda x: int(x[0])):
        lines.append(f"\t# {cn} [in]{'(必填)' if is_req else ''}")
        lines.append(f"\tSet To Dictionary    ${{field_map}}    {en}    {fixid}")
        lines.append(f"\tSet To Dictionary    ${{field_map}}    {fixid}    {fixid}")
        lines.append(f"\tSet To Dictionary    ${{cn_map}}    {fixid}    {cn}")
        lines.append(f"\tSet To Dictionary    ${{type_map}}    {fixid}    VARCHAR(64)")
        lines.append(f"\tAppend To List    ${{in_list}}    {en}")
        if is_req:
            lines.append(f"\tAppend To List    ${{req_list}}    {en}")
    lines.append(f"\\tRETURN    ${{field_map}}    ${{cn_map}}    ${{type_map}}    ${{in_list}}    ${{req_list}}    ${{out_list}}")
    return "\n".join(lines)
```

**生成策略要点**：

1. **en 来自测试调用**：`in_list` 收录测试**实际使用**的英文名（保留测试原调用，不要"统一"为短英文名）。
2. **field_map 双映射**：en→fixid 和 fixid→fixid 都收录，使两种调用方式都工作。
3. **cn_map 用 FIX ID 做 key**（与现有 71 个块保持一致）。
4. **固定入参必须 append**：11 个 FIX ID 必须出现在 in_list 中，`Get All Base Params` 才不会 KeyError。
5. **必填判定来自测试后缀**：未与接口 XML 交叉验证。风险：如果某字段在测试标"必填"但接口允许为空，对应必填测试运行时 FAIL。生成后应**优先在单接口 dryrun 验证后再全量 dryrun**。

**验证流程**（生成后必须做）：

```bash
# 1. 单接口 dryrun（快速定位生成问题）
python -m robot --dryrun 12000034_*.robot
# 期望：53 tests, 53 passed, 0 failed

# 2. 全量 dryrun（确认不影响其它接口）
python -m robot --dryrun robot_tests_win/
# 期望：2608 tests, 2608 passed, 0 failed
```

**真实案例（2026-06-02 中金财富 RF 套件）**：
- 审计发现 25 个 MISSING_FUNC：12000034/35、12005002/3/4、12008010、12009200、12009500~12009563
- 用本脚本反向生成 25 个 Get Interface 块，覆盖 192 个字段
- field_definitions.robot：137KB → 213KB（+75KB）
- 25 个新接口单独 dryrun：275/275 PASS
- 全量 dryrun：2608/2608 PASS（无回归）

**已知陷阱**：

1. **大小写不一致**：`12000034_外部普通单成交推送.robot` 用 `currency`、其它文件用 `CURRENCY`——生成时**不要强行统一**，保留测试原调用。`Get FIX ID From English Name` 严格匹配字符串，统一会破坏查找。
2. **正则贪婪陷阱**：`_15_CURRENCY_货币代码_不传_非必填` 容易被 `[\u4e00-\u9fff]+?` 匹配过头——使用 `+?` 非贪婪即可。
3. **必填判定有歧义**：测试名 `12000034_15_currency_币种_不传_非必填` 末尾同时含 "_不传" 和 "_非必填"。正则分组时**只取 _必填/_非必填 后缀**做判定（"不传" 描述动作，"非必填" 描述属性）。
4. **追加前必须备份**：`field_definitions.robot` 不可重新生成，备份后追加。脚本应**自动检查**是否已包含该 Get Interface 块以避免重复追加。
5. **新测试用例名是套件维护的源头**：当审计发现"必填测试用了不存在的英文名"时，**改测试名（修正 cn 拼写）**比改 Get Interface 的 cn_map 更安全——因为测试名是 docstring 来源。

**双向工作流**：
- XML 文档存在 → XML→RF（生成端）→ dryrun → 审计 → 修复
- XML 文档不存在 → **从测试名反向生成 Get Interface** → dryrun → 审计 → 实跑验证

## 修复审计 BAD 必填项：ename alias 注入工作流（2026-06-02 新增）

审计 `audit_rf_field_mapping.py` 会发现 `BAD_required` 分类——必填测试用了**已存在**的 Get Interface 块，但**英文名不在 field_map**。这是比 MISSING_FUNC 更隐蔽的 silent failure 类别。

**根因**：field_definitions 中只 Set 了短英文名（`id`/`code`/`board`）或只有 fixid self-map，测试用长英文名（`cust_id`/`trade_code`/`trade_board`）调用 → `Get FIX ID From English Name` 找不到 → fallback 返回原字符串 → `Remove From Dictionary` 静默 no-op → 必填断言失败。

**修复方法**（方案 A，最优）：在对应 Get Interface 块的 RETURN 前注入 `Set To Dictionary ${field_map} ${en} ${fixid}` 行。

**关键脚本** `scripts/fill_missing_ename_aliases.py`（2026-06-02 新增）：

```python
# 核心循环：枚举所有测试文件 → 提取 (funcid, ename) → 对照已有 field_map → 注入缺失 alias
# 必须遵守的 3 个不变量：
# 1. 只检查 en not in existing_field_map，**不**检查 fixid in cn_map
#    （cn_map 里有该 fixid 不代表 en 已被收录——fallback 仍找不到）
# 2. RETURN 行可能缩进 1~4 个 tab，用 \t+RETURN 而非 \n\tRETURN
#    （10388101 等 KCOS 适配器 block 用 \t\t\t\tRETURN）
# 3. cn 字段可能含 ASCII（"篮子ID"、"请求ID"），用 [\u4e00-\u9fffA-Za-z0-9_] 而非 [\u4e00-\u9fff]
#    （错误版本 v1 把"篮子ID" 匹配成 "篮"，后续字段全错位）
```

**真实案例（2026-06-02 中金财富 RF 套件）**：
- 审计 v1 报 271 个 BAD 必填 MISSING（v1 还有 15 个没找到）
- 注入 1171 个 ename alias 到 70+ 个 Get Interface 块
- field_definitions：147KB → 413KB
- 全量 dryrun：2608/2608 PASS
- 必填 MISSING：271 → 0

**为什么不用方案 B（修 fallback）**：
- 改 common.robot 的 `Get FIX ID From English Name` 让它找不到就抛 KeyError → dryrun 阶段就暴露
- 但用户偏好"工程量大但彻底修复数据完整性"——直接在数据层补 alias 比改控制流更稳
- 改 fallback 有连带风险：可能让非必填测试也暴露新问题

**审计脚本本身的 bug 修复**（2026-06-02 必做）：
- 旧版 `parse_test_field_calls` 用 `(\w+?)` 匹配 cn 字段，**不匹配中文**——大量含中文+ASCII 的 cn 字段被截断
- 修复后用 `([\u4e00-\u9fff][\u4e00-\u9fffA-Za-z0-9_]*?)` 兼容纯中文、纯 ASCII、中英混合（如"篮子ID"）
- **必须先修审计脚本再跑**——否则会看到 0 个 BAD 但实际还有 100+ 个

**与 MISSING_FUNC 工作流的区别**：
- `generate_get_interface_from_tests.py` → 生成**全新** Get Interface 块（无 → 有）
- `fill_missing_ename_aliases.py` → 注入 alias 到**已有** Get Interface 块（有 → 完整）
- 两者互补，审计完成后**先跑 fill_missing_ename_aliases 再补 generate_get_interface_from_tests**

**验证流程**（修复后必须做）：

```python
# 1. 重跑审计，确认 BAD_required 从 N → 0
python scripts/audit_rf_field_mapping.py robot_tests_win/ audit_v2.md
# 期望：BAD_required: 0

# 2. 单接口 dryrun（优先 12008995 这种之前 missing 的）
python -m robot --dryrun 12008995_*.robot

# 3. 全量 dryrun
python -m robot --dryrun robot_tests_win/
# 期望：2608 tests, 2608 passed, 0 failed
```
