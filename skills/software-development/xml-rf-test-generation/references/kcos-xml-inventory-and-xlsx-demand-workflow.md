# KCOS XML 速查表 + xlsx 需求文档工作流

## 1. KCOS XML 速查表（中金财富项目）

| 接口前缀 | 真实 XML 绝对路径 | 编码 | 结构 | 备注 |
|----------|-------------------|------|------|------|
| 10388xxx (事务) | `E:\金证上海总部\malbmtest\MaCliApiTest\KCOS事务功能标准接口文档.xml` | UTF-8 | root > lbm funcid | 必填 √/X，name 格式 `中文_ENGLISH_NAME` |
| 10301xxx (内部) | `E:\金证上海总部\malbmtest\MaCliApiTest\KCOS内部功能标准接口文档.xml` | UTF-8 | root > lbm | 同上 |
| 10302xxx (柜面) | `E:\金证上海总部\malbmtest\MaCliApiTest\KCOS柜面功能标准接口文档.xml` | UTF-8 | root > lbm | 同上 |
| 10303xxx (查询) | `E:\金证上海总部\malbmtest\MaCliApiTest\KCOS查询功能标准接口文档.xml` | UTF-8 | root > lbm | 6行一段 |
| 120xxxxx (SES 策略) | `E:\金证上海总部\中金财富新策略执行平台\KS4_SES_策略业务接口_20260527.xml` | UTF-8 | root > lbm | name 格式 `中文_english_name` |
| 103→120 适配器 | `E:\金证上海总部\中金财富新策略执行平台\maAdapterKCos.xml` | **gb2312** | ma > adapter > modules | 必须先解码 |

**项目根目录**：`E:\金证上海总部\中金财富新策略执行平台\`
**KCOS XML 散落点**：`E:\金证上海总部\malbmtest\MaCliApiTest\`（**不在项目根目录里**）

## 2. 用 regex 找接口字段（跨 XML 通用）

```python
import re

def find_lbm(text, funcid):
    m = re.search(rf'<lbm\s+funcid="{funcid}"[^>]*>(.*?)</lbm>', text, re.DOTALL)
    if not m: return None
    body = m.group(1)
    return {
        "in":  [{"fix": a.get("fix"), "name": a.get("name"), "type": a.get("type",""),
                 "required": a.get("required","")}
                for a in (dict(re.findall(r'(\w+(?::\w+)?)="([^"]*)"', x.group(1)))
                          for x in re.finditer(r'<in\s+([^/]+)/?>', body))],
        "out": [{"fix": a.get("fix"), "name": a.get("name"), "type": a.get("type","")}
                for a in (dict(re.findall(r'(\w+(?::\w+)?)="([^"]*)"', x.group(1)))
                          for x in re.finditer(r'<out\s+([^/]+)/?>', body))],
    }
```

## 3. maAdapterKCos.xml 编码处理

```python
with open(fp, "rb") as f:
    raw = f.read()
# 必须先解码再操作
text = raw.decode("gb2312", errors="ignore")
```

`maAdapterKCos.xml` 是 KCOS 极速柜台适配器配置，记录了 `103xxxxx → 12009xxx` 的转发规则。
**该文件可能在批量委托等新接口落地前未配置**——以 XML 是否含 `<module src="目标号">` 为准，**没有就别假设会转发**。

## 4. xlsx 需求文档 → 11 列手工测试用例工作流

**适用**：用户给 `KSMP金证智能策略执行平台需求列表导出文档_YYYYMMDDHHMMSS.xlsx` 类需求文档，要"生成 KCOS 格式的测试用例"。

### 4.1 需求 xlsx 结构（已验证）

- 通常 1 个 sheet `数据列表`
- 列：`id` / `类型` / `描述` / `主题` / `优先级` / `测试人员` / `报告人` / `升级内容` / `版本` / `状态` / `模块` / ...
- 关键字段定位：
  - **id**：KSMP-XXX
  - **类型**：故事 / 任务 / 缺陷
  - **主题**：需求标题
  - **升级内容**："需求描述/需求分析/实现概要/影响范围/测试要点/文件清单" 全文
  - **状态**：测试中 / 已完成 / ...

**陷阱**：升级内容里**只描述业务背景和实现概要**，**不列字段表**。要列字段必须从 XML 拿。

### 4.2 KCOS 手工测试用例 xlsx 模板（11 列）

位置：`E:\金证上海总部\中金财富新策略执行平台\KSMP_SES_接口测试\KCOS_10388101_10388101_策略委托_测试用例.xlsx`

**11 列**：`目录层级 | 用例名称 | 用例类型 | 关联需求编号 | 作者 | 优先级 | 步骤名 | 前置条件 | 执行步骤 | 预期结果 | 描述`

**命名约定**（KCOS 系列）：`KCOS_{fid}_{fid}_{接口名}_测试用例.xlsx`
**命名约定**（SES 系列）：`SES_{fid}_{fid}_{接口名}_测试用例.xlsx`

**复制模板 → 清空数据行 → 写新用例**：
```python
import shutil, openpyxl
shutil.copy2(template, out_path)
wb = openpyxl.load_workbook(out_path)
ws = wb.active
ws.delete_rows(2, ws.max_row)  # 保留第 1 行表头
```

### 4.3 用例生成模板（11 列表行）

**必填字段缺失（每字段 1 条 P1）**：
```python
[
    "KSMP_SES适配器/外部批量委托",
    f"验证{接口号}_{接口名}{中文名}字段缺失时返回错误",
    "自动化用例", funcid, "测试工程师", "P1",
    "步骤一", PRECONDITION,
    f"1. 构造{接口号}接口请求参数\n2. 缺失{中文名}(FIX_ID:{fix})字段\n3. 调用接口",
    f"1. 接口返回错误\n2. 提示{中文名}字段必填",
    f"FIX_ID:{fix} {en} 必填字段缺失测试"
]
```

**非必填字段不传 + 传空值（每字段各 1 条 P2）**：
- 名字加 "不传时正常处理" / "传空值时正常处理"
- 预期结果用 "字段为空或默认值"

**出参映射（总览 1 条 P0 + 每字段 1 条 P1）**：
- 总览："全部出参字段映射正确" 列出所有出参 FIX ID
- 逐字段：命名 "验证出参{cn}(FIX={fix})映射正确"

**业务场景（P0/P1/P2）**：
- 必填 1 条 P0 总览
- 正常路径 1-2 条 P0
- 边界/非法组合 P1
- 性能/并发 P2

**数据落库（非自动化用例）**：
- 验证 SES 出参字段能正确写入 `strategy_order` / `order_flow` / `strategy_entity` 表

### 4.4 需求文档可能引用不存在的接口

**真实情况（2026-06-03 KSMP-605）**：
- 需求文档提到 5 个接口：10388108 / 12000030 / 12000032 / 12000033 / 12000034
- maAdapterKCos.xml 完全没有 10388108 配置
- KS4_SES xml 中 **12000032 不存在**
- **12000030 / 12000033 / 12000034 存在**（28 in / 11 in / 30 in）

**处理**：
1. 拿到需求后**先列涉及的接口号 → 逐一搜 XML 验证存在性**
2. 不存在的接口在 xlsx 描述中**明确标『接口待定』**或**请求用户澄清**
3. maAdapterKCos.xml 暂时未配置的接口，xlsx 描述前置条件里写"待 KSMP-XXX 适配器落地"

### 4.5 常见前置条件模板

```python
PRECONDITION = (
    "1. MaCliApiTest测试环境就绪\n"
    "2. 服务器{funcid}{接口名}接口可用\n"
    "3. 适配器已部署并配置{src}→{dst}转发({需求号})\n"
    "4. 柜台接口可用(12000033/12000034)\n"
    "5. 准备完整的必填字段数据\n"
    "6. STKBD(FIX=60180)有效值'00'(深圳A股)/'10'(上海A股)"
)
```

## 5. 验收检查清单

生成 xlsx 后**必须用 openpyxl 验证**：
```python
wb = openpyxl.load_workbook(fp, data_only=True)
ws = wb.active
cases = sum(1 for r in range(2, ws.max_row+1) if ws.cell(r,2).value)
# 期望: 用例数 = max_row - 1
```

抽样检查 1-2 个用例的所有 11 列都有值。

## 6. 备份约定

- 修改现有模板前：复制为 `.bak_YYYYMMDD`
- 生成错版后修正：错版保留为 `_wrong_vN.xlsx`，新版本覆盖原文件
- 不删除用户已有文件，除非明确指令

## 7. 需求文档分类判断（接口字段层 vs 部署/配置层）— 2026-06-03 KSMP-585 教训

**关键判断**（写在动手生成 xlsx 之前）：

- 看需求"实现概要"段：含 `CSvc*` / `module src=` / `路由` / `配置文件` / `服务参数` / `部署脚本` → **配置层**
- 含 `lbm funcid=` / `字段` / `入参` / `出参` / `adapter` / `message` → **接口字段层**

**KSMP-585 案例（2026-06-03 配置层）**：

需求标题：`GTU需要支持按账户路由，同时支持将查询请求路由到备节点`
影响范围：`12009500-12009700查询接口发往备节点`
实现概要：`CSvcFuncSmpRouteReq服务增加参数 query_queue，格式：NODE_GID1=NODE_ID1:QUEUE_ID1,NODE_ID2:QUEUE_ID2;NODE_GID2=...`

→ **配置层**，不是接口字段层。xlsx 写法（61 用例）：

| 用例分类 | 数量 | 优先级 |
|---------|------|-------|
| 顶层总览（query_queue配置正确性） | 1 | P0 |
| query_queue 格式校验（标准/缺分号/缺 NODE_GID/QUEUE_ID 空） | 4 | P0-P1 |
| 主备切换（动态更新/都不可用/在途请求） | 3 | P0-P1 |
| 路由策略（优先主/主不可用走备/主恢复切回） | 3 | P0 |
| 19 个查询接口逐接口验证（主节点 + 主不可用走备） | 38 (19×2) | P1-P2 |
| 按账户路由（基础/未配置默认/会话保持） | 3 | P0-P1 |
| 业务场景（用户登录/资金查询/划拨流水/QPS） | 6 | P0-P2 |
| 配置层数据落库（gtusvr_config / gtu_switch_log / acct_route_config） | 3 | P1 |

**关键写作要点**：
- 几乎全部是"非自动化用例"（需人工启停服务/查配置）
- 前置条件：`GTU服务已部署 + query_queue已配置 + 主备节点队列已就位 + 准备好测试账户`
- `关联需求编号`用 `KSMP-585` 而非 funcid
- 落库表名 `gtusvr_config` / `gtu_switch_log` / `acct_route_config` 是按"实现概要"推断，**用例描述里注明"以上线后实际表名为准"**
- 19 个查询接口的"逐接口验证"统一格式（参考）：
  ```
  用例名：验证 12009500_用户登录API 主节点路由-正常查询成功
  步骤：1. 主备均健康  2. 调用 10301105→12009500 查询接口  3. 观察 GTU 日志
  预期：1. 请求路由到主节点 NODE_ID_1:QUEUE_ID_1  2. 备节点请求数=0  3. 查询返回正确
  ```

**KSMP-605 对比（2026-06-03 接口字段层）**：

需求标题：`对接金证极速柜台支持批量委托适配`
影响范围：`批量委托接口 10388108`
实现概要：`gtu通过maAdapterKcos.xml配置将消息转换成12000032消息` + `1.12000034.h,1.12000034.cpp`

→ **接口字段层**（涉及 10388108 / 12000030 / 12000033 / 12000034 4 个接口）。xlsx 写法：

| xlsx | 用例数 | 关联需求 |
|------|--------|----------|
| KCOS_10388108_外部批量委托_测试用例.xlsx | 69 | KSMP-605 |
| SES_12000030_外部普通单下单_测试用例.xlsx | 84 | KSMP-605 |
| SES_12000033_12000034_外部普通单应答与成交推送_测试用例.xlsx | 75 | KSMP-605 |
| KSMP-585_GTU按账户路由+查询备节点_测试用例.xlsx | 61 | KSMP-585 |
| **合计** | **289** | |

**KSMP-605 核心字段真相（避免再次推算错误）**：
- 10388108 真实定义（KCOS事务xml）：**21 in / 9 out**，必填核心是 `STRATEGY_TEXT (FIX=58, VARCHAR(32768))` ——批量委托整段策略信息塞在一个字段
- 不是我最初推算的"12000030 字段批量版 + 批量笔数数组"

**maAdapterKCos.xml 在新需求落地前的状态（2026-06-03）**：
- 10388108 / 12000030 / 12000032 / 12000033 / 12000034 均**未配置 module**
- query_queue / NODE_GID 关键字**0 次出现**
- xlsx 用例步骤前置条件中明确写"待 KSMP-605/585 适配器落地"——避免误导

**教训**：不要按需求标题的字面意思（如"查询接口路由"）推测试类型——**必须读"实现概要"段判断属于哪一层**。KSMP-585 需求标题像"19 个接口的路由测试"，但实际是"GTU 服务的 query_queue 配置 + 19 个接口的连通性 + 主备切换的运维级配置检查"——xlsx 内容因此完全是配置/部署视角，95% 是非自动化用例。

## 8. KCOS XML 中"复杂载体"字段识别

看到以下特征**立即警觉**，不要按字段名推字段类型或必填性：

- 字段名含 `STRATEGY_TEXT` / `STRATEGY_PARAM` / `BATCH_*` / `BASKET_*` / `cli_reference_*` ——通常是"包装另一组数据"的字段
- 字段类型 `VARCHAR(>1000)` 几乎一定是载体字段
- 字段名含中文动词（"委托信息"/"策略信息"/"篮子信息"）——优先查 XML，**不要按字面意思**推断里面有 trade_code/order_qty 等常规字段

**判断这类字段后**：
1. 必须用真实 XML 验证它确切的 fix ID / type / required
2. 在 xlsx 用例描述里说明"STRATEGY_TEXT 内填合法 JSON/XML 格式"
3. 单独写"STRATEGY_TEXT 格式校验"用例：合法 JSON / 非法 JSON / 空串 / 超长 / 部分笔字段缺失 / 重复订单号
4. **不要**试图在 xlsx 里展开 STRATEGY_TEXT 的子结构——子结构由适配器/柜台层解析，不在 KCOS 接口字段表里
