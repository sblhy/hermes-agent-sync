# 数据落库验证模式（strategy_xxx 表 ↔ SES 出参字段）

**场景**：手工测试用例 xlsx 在"出参映射"段**合并**验证 SES→KCOS 字段映射 + 字段值是否写入 KSMP 业务表。

**业务表位置**：`E:\金证上海总部\KSMP流水线\KSMP_SES_<version>_STD_标准版_<券商>\maServer\s_smp\script\table\ksmp_ses_mysql.sql`

**3 个常用落库表**：
- `strategy_entity` — 策略实体（条件单委托、启停、策略查询对应此表）
- `strategy_order` — 策略委托（普通单委托、撤单、委托查询、子委托查询对应此表）
- `strategy_execution` — 策略成交（成交查询对应此表）

## 接口 → 业务表 映射（来自 0601 接口文档 R2 关联表段）

| 转发接口 | 老→新接口 | 业务表 |
|----------|----------|--------|
| 条件单委托 | 10388101→12000001 | strategy_entity |
| 普通单委托 | 10388101→12000030 | strategy_order |
| 普通单撤单 | 10388102→12000031 | strategy_order |
| 策略启停 | 10388120→12000007 | strategy_entity |
| 策略查询 | 10388301→12001001 | strategy_entity |
| 委托查询 | 10388301→12001003 | strategy_order |
| 成交查询 | 10388312→12001007 | strategy_execution |
| 子委托查询 | 10388315→12001006 | strategy_order |

## 落库判定规则

出参的 `new_code`（小写）在表字段集里出现 → 落库；否则不落库。

```python
def extract_table(sql_path, table_name):
    with open(sql_path, "r", encoding="utf-8", errors="ignore") as f:
        content = f.read()
    pattern = rf"CREATE\s+TABLE\s+(?:IF\s+NOT\s+EXISTS\s+)?`?{table_name}`?\s*\((.*?)\)\s*(?:ENGINE|;)"
    m = re.search(pattern, content, re.IGNORECASE | re.DOTALL)
    if not m: return set()
    fields = set()
    for line in m.group(1).split("\n"):
        line = line.strip().rstrip(",").strip()
        if not line or line.startswith(("PRIMARY KEY", "KEY ", "INDEX ")): continue
        m2 = re.match(r"`?(\w+)`?", line)
        if m2: fields.add(m2.group(1).lower())
    return fields

table_fields = {t: extract_table(sql_path, t) for t in
                ["strategy_order", "strategy_entity", "strategy_execution"]}

# 出参字段是否落库
db_fields = [f for f in out_params if f["new_code"].lower() in table_fields[table]]
```

## 落库统计（2026-06-04 文档基线）

| 接口 | 业务表 | 出参字段数 | 落库字段数 |
|------|--------|-----------|-----------|
| 条件单委托 | strategy_entity | 33 | 20 |
| 普通单委托 | strategy_order | 33 | 18 |
| 普通单撤单 | strategy_order | 17 | 7 |
| 策略启停 | strategy_entity | 4 | 2 |
| 策略查询 | strategy_entity | 84 | 38 |
| 委托查询 | strategy_order | 78 | 47 |
| 成交查询 | strategy_execution | 29 | 28 |
| 子委托查询 | strategy_order | 57 | 35 |
| **合计** | | **335** | **195** |

非落库的字段通常是：
- 内部业务字段（如 EXE_INFO、EXE_STATUS）— 业务上不入库
- 纯出参响应字段（如 VARCHAR(1000) 这种无对应列名）
- 入参回显字段（占位）

## 用例命名规范（**合并版** — 2026-06 落地）

**不要拆成"出参段+独立落库段"**——合并成一段即可。完整 schema 见主 SKILL.md `### 5.1.1 合并版布局` 一节。

```
{接口中文名}/出参映射/
├── 验证SES {fid_new}→{table}表全部落库字段正确写入(出参映射+落库合并验证)   ← P0 总览
├── 验证SES.{新字段名}(FIX={新FIX})→{table}.{新列名}                            ← P1 落库字段
├── 验证SES.{新字段名}(FIX={新FIX})→(无落库)                                    ← P1 非落库字段
└── 验证N个SES出参字段按字典规则正确转换                                        ← P1 字典转换(合并)
```

## 合并版的 P1 单条 schema

**落库字段**（表里有列）：
```python
title = f"验证SES.{new_name}(FIX={new_fix})→{table}.{new_code}"
step  = (f"1. 调用SES {fid_new}接口获取响应\n"
         f"2. 适配器反向转换为KCOS {fid_old}格式\n"
         f"3. SQL: SELECT {new_code} FROM {table} WHERE ... LIMIT 1")
expect = (f"1. 适配器正确将 SES 字段 {new_name}(FIX={new_fix}) 映射到 KCOS {fid_old}\n"
          f"2. {table}表的{new_code}列值与SES响应字段{new_name}一致\n"
          f"3. 字段类型/长度匹配表结构"
          + (f"\n4. 转换规则: {rule}" if rule else ""))
```

**非落库字段**（表里无列）：
```python
title = f"验证SES.{new_name}(FIX={new_fix})→(无落库)"
step  = f"1. 调用SES {fid_new}接口获取响应\n2. 适配器反向转换为KCOS {fid_old}格式"
expect = (f"1. 适配器正确将 SES 字段 {new_name}(FIX={new_fix}) 映射到 KCOS {fid_old}\n"
          f"2. 该字段在{table}表中无对应列(仅作为出参传递,不落库)"
          + (f"\n3. 转换规则: {rule}" if rule else ""))
```

## 合并版 vs 分开版用例数对比

| sheet | 合并版(出参段) | 分开版(出参+落库) | 减少 |
|-------|----------------|-------------------|------|
| 条件单委托 | 35 | 18+21=39 | 4 |
| 普通单委托 | 35 | 20+19=39 | 4 |
| 普通单撤单 | 19 | 7+8=15 | -4 |
| 策略启停 | 6 | 7+3=10 | 4 |
| 委托查询 | 80 | 39+48=87 | 7 |
| 委托查询(SES侧) | 86 | 37+39=76 | -10 |
| 成交查询 | 31 | 28+36=64 | 33 |
| 子委托查询 | 59 | 38+37=75 | 16 |
| **合计** | **351** | **194+211=405** | **54** |

**用户偏好**：合并版（节省 13% 用例数 + 一条用例做完端到端）。

## 注意点

1. **不要假设所有出参都落库** — 业务表不一定有对应列。需要逐字段校验。
2. **字段名大小写不敏感** — 表里是 `strategy_no` 小写蛇形，文档也用小写，但 SQL DDL 可能是任意大小写，统一 `lower()` 后比对。
3. **PRIMARY KEY/INDEX 行要跳过** — `m.group(1)` 提取字段名时不能误把 `PRIMARY KEY` 当作字段名。
4. **不同版本的 SQL DDL 字段可能变化** — 重新跑用例前要重读表 schema，不能缓存太久。
5. **多表关联** — 一个 SES 出参字段可能只对应一张表（如 ret_code 在 strategy_order 中存在但 strategy_execution 不一定有）。本模式只对单一目标表做校验。
6. **重写"出参段"为合并版时务必保留"分支路由"段** — 重写算法见 SKILL.md 5.1.1 节末尾的"关键陷阱"。
