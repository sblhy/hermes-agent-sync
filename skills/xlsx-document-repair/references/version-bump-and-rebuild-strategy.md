# 手工测试用例 xlsx 版本迭代工作流

**适用场景**：接口文档（接口转换 xlsx）发布新版本时，基于旧版手工测试用例 xlsx 生成新版，并补充落库验证 / 重写变更段。

## 版本号管理：copy + 双写

不要在原文件上修改——把旧版复制为新版本文件（带日期后缀），再在副本上编辑：

```python
import shutil
src = "E:/.../【中金财富】新策略平台接口转换_手工测试用例_20260601.xlsx"
dst = "E:/.../【中金财富】新策略平台接口转换_手工测试用例_20260602.xlsx"
shutil.copy2(src, dst)
# 之后所有 wb = openpyxl.load_workbook(dst) + wb.save(dst)
```

**优势**：
- 旧版可作为回滚点
- 文件名带日期，对应接口文档版本号（接口文档也在 `E:/.../` 下，日期后缀一致）
- 同时存在两个版本时，可以 `diff` 或并排对比

## 决策：整 sheet 重建 vs 局部 cell 编辑

不要一上来就重建。先**量化"差异覆盖率"**：

| 差异覆盖率 | 推荐动作 | 原因 |
|----------|---------|------|
| < 20% 行变更 | 局部 cell 编辑 | 整 sheet 重建会丢失原 sheet 的非数据属性（mergedCells/列宽/批注），且 sheet 顺序可能变化 |
| 20%~60% | 视情况：能用 `in-place` 就用 | `del wb[s]; create_sheet(s, index=N)` 重建会改变 sheet 在 wb 中的引用 |
| > 60% 或接口号本身变了 | 整 sheet 重建 | 重建后用 `del wb[s]; ws = wb.create_sheet(s, index=原位置)` 保持顺序 |

**0602 真实案例**：
- **普通单委托**：2 个 cell 改（入参名 + 落库名）+ 45 处 `12000020 → 12000030` 批量替换 → 全部 `in-place`
- **子委托查询**：入参新增 5 + 出参 60+ + 落库全重 → 整 sheet 重建

## 接口号变更的特殊处理

0602 子委托查询 SES 接口从 12001004 → 12001006。这意味着：
1. R2 关联需求编号 `10388315/12001004` → `10388315/12001006`
2. 所有用例名/步骤里 `SES 12001004` → `SES 12001006`（批量 `str.replace`）
3. 落库用例的 `fid_new` 变量同步更新
4. 分支路由用例的描述里建议保留历史："分支路由：10388315→12001006(0602版号变更,原12001004)"

**陷阱**：批量 `str.replace("12001004", "12001006")` 时要小心——如果新文档里有"原 12001004"的备注说明（应保留），需要更精确的替换模式或事后检查。

## 跨版本发现"原 xlsx 错号"的处理

做版本对比时，常会发现"老版本里的错号"——比如 0601 普通单委托的出参用例步骤里到处写 `SES 12000020`（应是 12000030）。这些错号与版本差异无关，是历史遗留。

**批量修正确号**：

```python
import openpyxl
wb = openpyxl.load_workbook(target_xlsx)
ws = wb[target_sheet]
fixed = 0
for r in range(2, ws.max_row + 1):
    for c in [2, 4, 9, 10, 11]:  # 用例名/关联需求/步骤/预期/描述
        v = ws.cell(r, c).value or ""
        if "12000020" in str(v):
            ws.cell(r, c).value = str(v).replace("12000020", "12000030")
            fixed += 1
wb.save(target_xlsx)
print(f"已修正 {fixed} 处 12000020→12000030")
```

修完后再扫一遍确认：

```python
wb = openpyxl.load_workbook(target_xlsx, data_only=True)
errors = []
for s in wb.sheetnames:
    ws = wb[s]
    for r in range(2, ws.max_row + 1):
        for c in [2, 4, 9, 10, 11]:
            v = ws.cell(r, c).value or ""
            if "12000020" in str(v) or "12000021" in str(v):
                errors.append((s, r, c, str(v)[:50]))
print("残留:", errors if errors else "无")
```

## 0602 子委托查询"全 sheet 重建"工作流

```python
HEADER = ["目录层级", "用例名称", "用例类型", "关联需求编号", "作者", "优先级",
          "步骤名", "前置条件", "执行步骤", "预期结果", "描述"]
PRE_IN = "1. MaCliApiTest测试环境就绪\n2. 适配器服务已部署并配置分支路由\n3. SES侧12001006接口可用\n4. 测试账号有历史委托数据可查"
PRE_DB = "1. MaCliApiTest测试环境就绪\n2. 适配器服务已部署并配置分支路由\n3. SES侧12001006接口可用\n4. MySQL数据库连接可用，可访问ksmp_ses库"

# 删除原 sheet 并重建（保持原顺序）
sheet_name = "子委托查询_10388315"
if sheet_name in wb.sheetnames:
    del wb[sheet_name]
ws = wb.create_sheet(sheet_name)  # 加 index=N 保持原位置

# 写表头
for c, v in enumerate(HEADER, 1):
    ws.cell(1, c).value = v

# 用 row 计数累加
row = 2
# 入参段: 1 总览 + N 字段 + 1 无映射
ws.cell(row, 2).value = "验证10388315→12001006全部字段正确映射转发"
# ... 写各列 ...
row += 1
for m in in_mapping:
    ws.cell(row, 2).value = f"验证{m[0]}({m[2]})→{m[4]}({m[6]})"
    # ...
    row += 1
# 出参段 / 落库段同样模式

wb.save(target_xlsx)
```

**关键技巧**：用 `row` 变量累加，不假设每段固定长度。`if sheet_name in wb.sheetnames: del wb[sheet_name]` 是必须的——否则 `create_sheet` 会因重名报错。

## 单元测试式校验

每次改完一个 sheet，做 3 项检查：

1. **数字自洽**：入参段"X 个映射字段" / 落库段"Y 个可写入表" / 实际 `len(mapping)` 三者一致
2. **接口号一致性**：所有用例的"关联需求编号"和用例名/步骤里的 fid 一致
3. **预期结果 schema**：每条用例的预期结果至少含 1 个 `\n` 分隔的多行断言（结构化预期）

```python
# 校验
for r in range(2, ws.max_row + 1):
    expect = ws.cell(r, 10).value or ""
    if expect and "\n" not in expect:
        print(f"⚠ R{r} 预期结果单行: {expect[:60]}")
```

## 0602 关键经验总结

1. **接口号变更要先扫全文**：`str.replace(fid, new_fid)` 后立即扫一次残留，避免"原 12001004"备注里也被改掉
2. **批量 `in-place` 替换是 0602 普通单委托的有效率做法**（45 处错号 1 次扫描 + 1 次保存就完事）
3. **整 sheet 重建是 0602 子委托查询的唯一选择**（出参段 60+ 字段全变）
4. **"全部字段映射转发"用例里的数字要回算**——新增入参字段后该数字会过时（详见 SKILL.md "全部字段映射用例的数字要更新" 节）
5. **落库段整段重写优先于逐 cell 改**——出参字段名/类型变了，原 `new_code` 落库表名也要变
