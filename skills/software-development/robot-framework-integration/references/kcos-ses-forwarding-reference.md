# KCOS→SES转发测试参考 (2026-05-26)

## Excel映射文件结构

文件：`【中金财富】新策略平台接口转换_20260525_fixed.xlsx`

**列索引对照：**
| 列索引 | 内容 | 示例 |
|--------|------|------|
| 0 | 老字段中文名 | 资产账户 |
| 1 | 老字段英文名 | CUACCT_CODE |
| 2 | 老字段类型 | VARCHAR(16) |
| 3 | 必填标记 | Y |
| 4 | 老字段FIX ID（数字） | 8920 |
| 6 | 新字段中文名 | 资金账户 |
| 7 | 新字段英文名 | cash_acct |

**Sheet命名规则：**
- `{接口名}-{老接口号}` — 单映射
- `{接口名}-{老接口号}({新接口号})` — 多映射需用括号区分

**启停接口特殊处理：**
- Sheet名：`启停接口-12000007`
- 新接口功能号从Sheet名提取：`re.search(r'(\d+)', sheet)`

## old_to_new_mapping.robot 关键字设计

**关键字命名：** `Get Old To New Mapping {老接口号}_{新接口号}`

**返回字典格式：** `{老字段英文名: 新字段FIX ID}`

```robot
Get Old To New Mapping 10388301_12001001
    ${old_to_new}=    Create Dictionary
    # 老字段(中文) → 新字段(FIX:新FIX_ID) [必填]
    Set To Dictionary    ${old_to_new}    CUACCT_CODE    10025
    Set To Dictionary    ${old_to_new}    QUERY_FLAG    60106
    RETURN    ${old_to_new}
```

**查找新字段FIX ID方法：**
1. 从Excel列7获取新字段英文名（如 `cash_acct`）
2. 在 `field_definitions.robot` 的 `Get Interface {新接口号}` 中查找对应FIX ID

## 测试用例文件命名

```
转发_{接口名}-{老接口号}_转发_{新接口号}.robot
```

示例：
- `转发_委托查询-10388301_转发_12001001.robot`
- `转发_委托查询-10388301_转发_12001003.robot`（同一老接口多映射）
- `转发_启停接口-10388120_转发_12000007.robot`

## 测试用例名称格式

```
{老接口}_{新接口}_入参验证_{老字段中文}_{老FIX}_to_{新字段中文}_{新FIX}
```

示例：`10388301_12001001_入参验证_查询方向_9080_to_查询方向_60106`

## 测试流程

1. `${params}=    Get All Base Params {老接口号}` — 获取老接口参数
2. `${ret}=    Call Api By Func Id With Remove {老接口号} ${params} {字段FIX}` — 删除老字段
3. KCOS转发器自动完成老→新转换
4. 断言：`Should Be Equal As Integers ${msg_code} -243003`
5. 断言：`Should Contain ${msg_text} {新字段中文名}`

## 固定入参处理（8800-8999范围）

| FIX ID | 字段名 | 正确值 | 来源 |
|--------|--------|--------|------|
| 8826 | CUACCT_TYPE | ${DEFAULT_CUACCT_TYPE}=0 | Get Common Params |
| 8920 | CUACCT_CODE | ${DEFAULT_CUACCT_CODE}=88888888 | Get Common Params |

**问题根因：** `Get Placeholder By Type` 对8800-8999范围字段也生成`TEST_${fix}`占位值，覆盖正确值

**修复方法：** 在FOR循环中跳过8800-8999
```robot
IF    ${fix} >= 8800 and ${fix} <= 8999
    Continue For Loop
END
```

## 8个转发接口汇总

| 关键字 | 老接口 | 新接口 | 字段数 |
|--------|--------|--------|--------|
| Get Old To New Mapping 10388101_12000001 | 10388101 | 12000001 | 57 |
| Get Old To New Mapping 10388101_12000030 | 10388101 | 12000030 | 58 |
| Get Old To New Mapping 10388102_12000031 | 10388102 | 12000031 | 16 |
| Get Old To New Mapping 10388120_12000007 | 10388120 | 12000007 | 8 |
| Get Old To New Mapping 10388301_12001001 | 10388301 | 12001001 | 52 |
| Get Old To New Mapping 10388301_12001003 | 10388301 | 12001003 | 50 |
| Get Old To New Mapping 10388312_12001005 | 10388312 | 12001005 | 35 |
| Get Old To New Mapping 10388315_12001004 | 10388315 | 12001004 | 41 |
