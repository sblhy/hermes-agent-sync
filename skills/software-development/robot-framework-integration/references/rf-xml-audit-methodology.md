# RF 测试用例 XML 覆盖核查方法论

本文档记录 Robot Framework 测试用例与接口文档（XML）交叉核验的标准流程。

---

## 核心问题

RF 测试用例（`common.robot` + 测试文件）是否与接口定义 XML 保持一致？

---

## 两轮评审法（Two-Pass Review）

### 第一轮：结构与一致性
目标：快速发现明显问题。

| 检查项 | 命令/方法 | 预期 |
|--------|----------|------|
| Tab 缩进 | 扫描所有 `.robot` 文件关键字行首字符 | 全部为 `\t`，无空格 |
| 功能号覆盖 | 对比文件名 func_id vs `common.robot` Get Interface | 完全一一对应 |
| req_list ⊆ in_list | 解析 Get Interface 块 | 所有必填字段都在入参中 |
| 接口调用指向正确 | `Get Interface (\d{8})` 出现在正确的测试文件中 | 无跨文件错误引用 |

```python
# 快速扫描：关键字行首字符检查
for fname in os.listdir(base):
    if not fname.endswith(".robot"):
        continue
    with open(path) as f:
        for i, line in enumerate(f, 1):
            if line and line[0] == ' ' and not line.startswith("    "):
                issues.append((fname, i, line))  # 1 space but not 4-space indent
```

---

### 第二轮：字段语义与 XML 对齐
目标：验证字段定义与权威文档一致。

#### 1. 解析 SES XML

SES XML 结构特点：
- 完整接口：`<lbm funcid="XXXXXXXX" name="...">...<in>...<out>...</lbm>`
- **空壳接口（stub）**：`<lbm funcid="XXXXXXXX" name="..." />`（自闭合，无字段）
- 字段格式：`<in name="中文名_英文名" fix="FIX_ID" required="√|X" type="..." />`
- 英文字段名从 `_` 后截取：`"客户号_cust_id"` → `en="cust_id"`, `cn="客户号"`

```python
import re
# 自闭合 stub 检测
lbm_stub = re.compile(r'<lbm\s+funcid="(\d{8})"\s+name="([^"]+)"[^>]*/>')
# 完整块检测
lbm_full = re.compile(r'<lbm\s+funcid="(\d{8})"\s+name="([^"]+)"[^>]*>(.*?)</lbm>', re.DOTALL)
```

#### 2. FIX ID 冲突检测（重要！）

**同名字段 IN/OUT 方向使用不同 FIX ID** — 这是最隐蔽的 bug：

```
SES XML 12009008 示例：
  IN:  <in name="外部订单编号_ext_ord_id" fix="60205" ...>
  OUT: <out name="外部订单编号_ext_ord_id" fix="60031" ...>

RF 的处理方式（错误）：
  field_map 中 ext_ord_id → 60205（IN 和 OUT 统一映射）

正确做法：
  field_map 中应分别记录 IN 和 OUT 的 FIX ID，或在接口文档中标注冲突字段
```

检测脚本逻辑：
```python
# 对每个接口，分别提取 IN 和 OUT 字段的 FIX ID
ses_in = {f["en"]: f["fix"] for f in ses["in"]}
ses_out = {f["en"]: f["fix"] for f in ses["out"]}

# 查找 IN≠OUT 的字段
for field_name in ses_in:
    if field_name in ses_out and ses_in[field_name] != ses_out[field_name]:
        print(f"CONFLICT: {field_name} IN={ses_in[field_name]} OUT={ses_out[field_name]}")
```

#### 3. 必填字段一致性

```python
# SES required="√" 对应 RF req_list
ses_req = {f["en"] for f in ses["in"] if f["required"]}
rf_req = rf["req"]

# 差集检查
missing_in_rf = ses_req - rf_req      # SES 必填但 RF 未标记
extra_in_rf = rf_req - ses_req         # RF 标记必填但 SES 非必填
```

---

## SES XML 空壳接口（Stub）

以下接口在 SES XML 中为自闭合标签（无字段定义），且测试文件也不存在：

| func_id | 名称 |
|---------|------|
| 12009003 | 资金查询请求 |
| 12009004 | 持仓查询请求 |
| 12009005 | 下单试算_购买力请求 |
| 12009006 | 改单试算_购买力请求 |

这些接口需要从 `common.robot` 中移除对应 Get Interface 定义，或补充完整字段定义。

---

## 接口来源速查表

| 接口前缀 | 权威来源 |
|---------|---------|
| 1200xxxx（KSMP SES） | `KS4_SES_策略业务接口.xml` |
| 103881xx | `KCOS内部功能标准接口文档.xml` |
| 103883xx | `KCOS查询功能标准接口文档.xml` |
| 10388xxx | `KCOS事务功能标准接口文档.xml` |
| 10388xxx（柜面） | `KCOS柜面功能标准接口文档.xml` |
| 10304xxx / 10305xxx | `极速交易系统-对接辅助接口接口文档.xml` |

**注意**：以下4个接口在所有 XML 中均不存在，可能来自 MaCliApiTest 内置协议：
- 10301034（证券市值额度查询）
- 10302001（证券交易买卖委托申报）
- 10303002（可用股份查询）
- 10303131（股份汇总查询）

---

## 典型 Bug 模式

### 1. FIX ID 跨接口复用导致命名不一致

175 个 FIX ID 在多个接口间复用，大多数是正常业务字段（客户号、证券账户等），但以下情况是真正冲突：

```python
# 正常复用（语义一致）
FIX_ID=60004 "cust_id" 客户号 → 在 1200xxxx 系列中统一使用

# 异常冲突（同 ID 不同语义）
FIX_ID=15 "CURRENCY" vs "currency"（大小写）
FIX_ID=40 "ord_type" vs "STK_BIZ_ACTION"
FIX_ID=58 "free_text" vs "ORDER_TEXT"
```

### 2. 英文字段名大小写不统一

同一 FIX ID 在不同接口中英文字段名大小写不同（`currency` vs `CURRENCY`），可能影响大小写敏感系统的断言。

### 3. 同名字段 IN/OUT 不同 FIX ID（如上 12009008 ext_ord_id）

---

## 本次核查结果摘要（2026-05-23）

| 指标 | 结果 |
|------|------|
| SES XML 有效接口 | 44（含4个stub） |
| common.robot 接口 | 71 |
| SES XML vs RF 字段一致性 | ✅ 43/43 完全对齐 |
| 发现真实 bug | 1（12009008 ext_ord_id OUT FIX ID） |
| 接口无 XML 来源 | 4（10301034/10302001/10303002/10303131） |
| SES stub 接口 | 4（12009003~12009006） |
