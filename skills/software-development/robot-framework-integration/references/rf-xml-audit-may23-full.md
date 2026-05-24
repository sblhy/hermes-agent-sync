# RF 测试用例全面评审方法与发现（2026-05-23）

## 评审目标
对 `robot_tests_win` 目录下的 Robot Framework 测试用例进行全面代码评审与字段一致性核查。

## 目录结构
- `common.robot` — 8122行，71个 Get Interface 关键字，358KB
- `init.robot` — HOST 配置
- `business_keywords.robot` — 301行，辅助关键字
- `73个测试用例.robot` — 1250个测试用例

## 关键发现

### 1. SES XML 结构解析（重要方法论）

SES XML 格式为 `<lbm funcid="12xxxxxx" name="..." ...>...</lbm>`，**不能用简单的自闭合标签判断 stub**。

**正确方法**：找到每个 `<lbm` 位置，判断 `>` 之后的下一个标签：
- `>'<lbm` → stub（后面紧跟另一个 `<lbm`，无内容）
- `>'<in ` 或 `>'<out ` → full interface（有字段定义）
- `>'</lbm>` → full interface（可能有空内容）

```python
# 关键解析逻辑
for m in re.finditer(r'<lbm\s+funcid="(\d{8})"', ses_content):
    gt = ses_content.index(">", m.start())
    nxt = ses_content[gt+1]
    if nxt == '<' and ses_content[gt+2:gt+6].strip().startswith('/'):
        stub_ids.append(m.group(1))  # </lbm> immediately after
    elif nxt == '<' and ses_content[gt+2:gt+6].strip().startswith(('in ','out ')):
        full_ids.append(m.group(1))   # <in ...> or <out ...>
    elif nxt == '/' or (nxt == '<' and ses_content[gt+2] == 'l'):
        stub_ids.append(m.group(1))  # self-closing or next <lbm
```

**教训**：初次用 `re.DOTALL` 模式匹配 `</lbm>` 再判断内容，会把 stub 也误判为 full 接口。

### 2. `ext_ord_id` FIX ID 不一致（唯一真实差异）

| 接口 | IN | OUT |
|------|-----|-----|
| 12009003 SES XML | 60205 | 60031 |
| 12009008 SES XML | 60205 | 60031 |
| RF field_map | 60031（统一） | 60031 |

**现状**：
- `Get FIX ID From English Name` 返回 `field_map['ext_ord_id']` = **60031**
- 测试用例调用链：keyword → `Get FIX ID From English Name` → 获得 **60031** → `Remove From Dictionary ${unfixpram} 60031`
- 测试用例名称写的是 `60205_ext_ord_id`，但实际删除的是 **60031**
- **测试逻辑正确**，但命名与 SES XML 不符

**服务器行为确认前**无需修改；如服务器确认为 IN=60205，则需将 `in_list` 中 `ext_ord_id` 的 FIX ID 改为 60205。

### 3. 完整关键字调用链（核心架构）

```
测试用例关键字：
  非必填字段不传    12009008    ext_ord_id
      ↓
Get FIX ID From English Name(${func_id}, ${field_name})
  → Run Keyword → Get Interface 12009008
  → field_map = ${res}[0]
  → ${fix_id} = Get From Dictionary ${field_map} ext_ord_id
  → Return: 60031
      ↓
Get All Base Params(${func_id})
  → 创建 params dict（protocol fields + all in_fields with placeholder values）
      ↓
Call Api By Func Id With Remove(${func_id}, ${params}, ${fix_id}=60031)
  → 创建 fixpram（protocol fields）+ unfixpram（business fields）
  → Remove From Dictionary ${unfixpram} 60031  ← ext_ord_id 被删除
  → MaCliCallTest → 发送请求
```

### 4. Tab vs 空格缩进验证

验证方法：读取文件原始字节，检查首字符是否为 `\t`：

```python
with open(path, "rb") as f:
    first_byte = f.read(1)
    if first_byte == b'\t':
        # Tab-indented keyword body
```

结果：76/76 个 .robot 文件均使用 Tab，无空格缩进。

### 5. 测试用例计数方法

正确方式：用正则 `^\s{0,2}\w+\s+120\d{5}` 匹配测试用例行（不匹配 `*** Settings ***` 等）：

```python
tc_count = len(re.findall(r"^\s{0,2}\w+\s+120\d{5}", content, re.MULTILINE))
```

### 6. "重名检测"假阳性

用关键字名（如 `必填字段缺失`）搜索匹配时，会同时匹配到：
- **真正的测试用例名**：`必填字段缺失` 本身作为测试用例名
- **关键字调用行**：如 `必填字段缺失    12009008    cust_id`

两者语义完全不同。前者是 TC 名，后者是 keyword call。区分方法：关键字调用行在 `*** Test Cases ***` 段内且有 Tab 缩进。

## 核实结论

| 项目 | 状态 |
|------|------|
| HOST 配置一致性 | ✅ 10.81.21.25 |
| Tab 缩进 | ✅ 76/76 文件 |
| SES 字段一致性 | ✅ 43/43 接口 |
| XML 覆盖率 | ✅ 71/71 接口均有来源 |
| 唯一真实差异 | ⚠️ ext_ord_id IN FIX ID |
