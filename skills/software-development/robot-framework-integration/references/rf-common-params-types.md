# RF 固定入参类型定义 (2026-05-26 confirmed)

## 问题

`${fixpram}` 缺少字段类型，默认全部是字符串类型，导致测试验证生成的数据错误。

## 固定入参正确类型

| FIX域 | 列代码 | 列类型 | 必输 | 正确值 | 说明 |
|-------|--------|--------|------|--------|------|
| 8810 | F_OP_USER | VARCHAR(32) | √ | `8888` | 操作用户代码 |
| 8811 | F_OP_ROLE | CHAR(1) | √ | `1` | '1':客户, '2':柜员 |
| 8812 | F_OP_SITE | VARCHAR(256) | √ | `PC` | 操作站点，格式: `PC;IIP=...;...` |
| 8813 | F_CHANNEL | CHAR(1) | √ | `0` | '0':柜台 |
| 8814 | F_SESSION | VARCHAR(128) | √ | `0` | 会话凭证 |
| 8815 | F_FUNCTION | VARCHAR(16) | √ | `${func_id}` | 功能代码 |
| 8816 | F_RUNTIME | VARCHAR(32) | √ | `YYYY-MM-DD HH24:MI:SS.fff` | 调用时间(微秒3位) |
| 8821 | F_OP_ORG | SMALLINT | √ | `101` | 操作机构 |
| 8823 | F_SER_CHANNEL | VARCHAR(8) | X | `${EMPTY}` | 服务渠道(非必填) |
| 8826 | CUACCT_TYPE | CHAR(1) | √ | `0` | 账户类型 |
| 8920 | CUACCT_CODE | VARCHAR(16) | √ | `${EMPTY}` | 资产账户 |

## 错误类型值（已废弃）

| FIX域 | 错误值 | 问题 |
|-------|--------|------|
| 8813 | `F` | ❌ 错误，应为 `0` (CHAR(1)柜台渠道) |

## Get Common Params 关键字

```robot
Get Common Params
	[Documentation]    获取固定入参，按正确类型生成
	[Arguments]    ${func_id}
	${params}=    Create Dictionary
	Set To Dictionary    ${params}    8810    8888
	Set To Dictionary    ${params}    8811    1
	Set To Dictionary    ${params}    8812    PC
	Set To Dictionary    ${params}    8813    0
	Set To Dictionary    ${params}    8814    0
	Set To Dictionary    ${params}    8815    ${func_id}
	${timestamp}=    Get Current Timestamp
	Set To Dictionary    ${params}    8816    ${timestamp}
	Set To Dictionary    ${params}    8821    101
	Set To Dictionary    ${params}    8823    ${EMPTY}
	Set To Dictionary    ${params}    8826    0
	Set To Dictionary    ${params}    8920    ${EMPTY}
	RETURN    ${params}

Get Current Timestamp
	[Documentation]    返回格式: YYYY-MM-DD HH24:MI:SS.fff（微秒前3位）
	${result}=    Evaluate    __import__('datetime').datetime.now().strftime('%Y-%m-%d %H:%M:%S.%f')[:-3]
	RETURN    ${result}
```

## ⚠️ Pitfall: Get Current Timestamp 不要使用DateTime库

错误方式（需要DateTime库，会导致 `No keyword with name 'Get Current Date' found`）：
```robot
${date}=    Get Current Date    result_format=%Y-%m-%d
${time}=    Get Time    time=%H:%M:%S
${result}=    Catenate    SEPARATOR=.    ${date} ${time}    ${ms}
```

正确方式（纯Python Evaluate，无依赖）：
```robot
${result}=    Evaluate    __import__('datetime').datetime.now().strftime('%Y-%m-%d %H:%M:%S.%f')[:-3]
```

## 架构变更 (2026-05-26)

旧架构: 每个关键字内部重复硬编码固定入参
新架构: 统一调用 `Get Common Params`，所有调用方共享同一份固定入参定义。

## ⚠️ Pitfall: Get All Base Params 会覆盖固定入参

`Get All Base Params` 合并固定入参（来自 `Get Common Params`）和业务字段（来自 `Get Interface`）。如果业务字段的 FIX ID 碰巧与固定入参相同（如 8826、8920），FOR 循环中的 `Set To Dictionary` 会**覆盖**固定入参的正确值。

**错误流程：**
1. `Get Common Params` → `{8826: '0', 8920: 'TEST_8920', ...}`（正确值）
2. `Get Interface` → 业务字段列表中包含 `8826`、`8920`
3. FOR 循环 → `Set To Dictionary ${params} 8826 'XXX'` 覆盖了原有正确值

**正确流程：FOR 循环中跳过固定入参字段**
```robot
Get All Base Params
    [Arguments]    ${func_id}
    ${params}=    Get Common Params    ${func_id}
    ${res}=    Run Keyword    Get Interface ${func_id}
    ${field_map}=    Set Variable    ${res}[0]
    ${type_map}=    Set Variable    ${res}[2]
    ${in_list}=    Set Variable    ${res}[3]
    # 固定入参FIX列表（跳过，避免覆盖Get Common Params中的正确值）
    ${skip_fixes}=    Create List    8810    8811    8812    8813    8814    8815    8816    8821    8823    8826    8920
    FOR    ${en}    IN    @{in_list}
        ${fix}=    Get From Dictionary    ${field_map}    ${en}
        ${is_skip}=    Evaluate    str($fix) in $skip_fixes
        Continue For Loop If    ${is_skip}
        ${typ}=    Get From Dictionary    ${type_map}    ${fix}
        ${ph}=    Get Placeholder By Type    ${fix}    ${typ}
        Set To Dictionary    ${params}    ${fix}    ${ph}
    END
    RETURN    ${params}
```

**固定入参FIX列表（必须跳过）：**
`8810, 8811, 8812, 8813, 8814, 8815, 8816, 8821, 8823, 8826, 8920`
