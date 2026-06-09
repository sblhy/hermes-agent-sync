# KCOS转发测试用例生成

## 背景

KCOS（老平台，1038开头接口）转发到KSMP/SES（新平台，12开头接口）的接口映射测试。

## Excel转换文件结构

`【中金财富】新策略平台接口转换_20260525_fixed.xlsx` 中每个Sheet对应一个接口映射：

| Sheet名 | 老接口 | 新接口 | 说明 |
|----------|--------|--------|------|
| 条件单委托-12000001 | 10388101 | 12000001 | 策略委托 |
| 普通单委托-12000030 | 10388101 | 12000030 | 外部普通单 |
| 普通单撤单-12000031 | 10388102 | 12000031 | 外部普通单撤单 |
| 启停接口-12000007 | 10388120 | 12000007 | 策略启停 |
| 委托查询-10388301 | 10388301 | 12001001 | 委托查询 |
| 委托查询-10388301(12001003) | 10388301 | 12001003 | 委托查询（另一版本） |
| 成交查询-10388312 | 10388312 | 12001005 | 量化成交查询 |
| 子委托查询-10388315 | 10388315 | 12001004 | 委托流水查询 |

## Excel列结构（第4行开始为数据）

| 列索引 | 内容 |
|--------|------|
| 0 | 老平台字段名（英文字段名） |
| 1 | 老平台FIX ID |
| 2 | 必填标记（Y=必填） |
| 3 | （空或备注） |
| 4 | 老平台功能号 |
| 5 | （空） |
| 6 | 新平台字段名 |
| 7 | 新平台FIX ID |

**注意**：Excel的styles.xml可能损坏，需用zipfile修复：
```python
import zipfile, shutil, os
src = "xxx.xlsx"
fixed = "xxx_fixed.xlsx"
with zipfile.ZipFile(src, 'r') as z:
    z.extractall("tmp_xlsx")
del os.path.join("tmp_xlsx", "xl", "styles.xml")
shutil.make_archive(fixed.replace(".xlsx",""), "zip", "tmp_xlsx")
os.rename(fixed.replace(".xlsx","")+".zip", fixed)
```

## 测试用例文件命名

格式：`转发_{接口名}-{老接口号}_转发_{新接口号}.robot`

示例：
- `转发_委托查询-10388301_转发_12001001.robot`
- `转发_启停接口-10388120_转发_12000007.robot`

## 测试用例名称格式

`{老接口}_{新接口}_入参验证_{老字段中文名}_{老FIX}_to_{新字段中文名}_{新FIX}`

示例：`10388301_12001001_入参验证_查询方向_9080_to_查询方向_60106`

## 重复测试用例问题

生成测试用例时，同一字段（如同名但不同FIX）可能出现在多个行中，导致重复测试用例。生成后需要检查并删除重复用例：

```python
# 检查重复：同一FIX出现在多个测试用例中
test_names = [tc['name'] for tc in test_cases]
duplicates = [name for name in test_names if test_names.count(name) > 1]
```

删除策略：保留第一个出现的，删除后续重复的。

## RF 6.x 断言语法

**正确写法（直接断言）：**
```robot
Should Be Equal As Integers    ${msg_code}    -243003
Should Contain    ${msg_text}    查询方向
```

**错误写法（Run Keyword If分支）：**
```robot
Run Keyword If    ${msg_code} == -243003    Should Contain    ${msg_text}    查询方向
Run Keyword If    ${msg_code} != -243003    Log    新接口返回非-243003: ${msg_code}
```

## 字段占位值规则

| 类型 | 占位值 |
|------|--------|
| CHAR(1) | 单字符如 `0`, `A` |
| INTEGER/BIGINT | `1` |
| VARCHAR | `TEST_${fix_id}` |

**固定入参（8800-8999）** 需要特殊处理，在`Get Placeholder By Type`的FOR循环中跳过：
```robot
IF    ${fix} >= 8800 and ${fix} <= 8999
    Continue For Loop
END
```

## old_to_new_mapping.robot 关键字命名

格式：`Get Old To New Mapping {老接口}_{新接口}`

注意：同一个老接口可能转发到多个新接口（如10388301→12001001和10388301→12001003），需要区分。

## 关键FIX ID

| 字段 | FIX ID | 说明 |
|------|--------|------|
| CUACCT_TYPE | 8826 | 账户类型，CHAR(1) |
| CUACCT_CODE | 8920 | 资产账户 |
| QUERY_FLAG | 9080 | 查询方向 |
| QUERY_NUM | 8992 | 查询行数 |
