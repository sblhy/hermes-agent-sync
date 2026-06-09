# KCOS转发测试 - common.robot 固定入参规范

## 固定入参定义 (FIX域 8810-8920)

| FIX域 | 字段名 | 类型 | 必填 | 示例值 |
|-------|--------|------|------|--------|
| 8810 | 操作用户代码 | VARCHAR(32) | √ | 8888 |
| 8811 | 操作用户角色 | CHAR(1) | √ | 1 (客户)/2 (柜员) |
| 8812 | 操作站点 | VARCHAR(256) | √ | PC |
| 8813 | 操作渠道 | CHAR(1) | √ | 0 (柜台) |
| 8814 | 会话凭证 | VARCHAR(128) | √ | 0 |
| 8815 | 功能代码 | VARCHAR(16) | √ | ${func_id} |
| 8816 | 调用时间 | VARCHAR(32) | √ | YYYY-MM-DD HH24:MI:SS.fff |
| 8821 | 操作机构 | SMALLINT | √ | 101 |
| 8823 | 服务渠道 | VARCHAR(8) | × | ${EMPTY} |
| 8826 | 账户类型 | CHAR(1) | √ | 0 |
| 8920 | 资产账户 | VARCHAR(16) | √ | 88888888 |

## 关键修复记录

### 2026-05-26: CHAR(1)占位值错误

**问题**：`Get Placeholder By Type` 对 `CHAR(1)` 字段生成 `TEST_8826`（9字符），导致长度溢出错误1101。

**修复**：
1. `common.robot` 新增专用变量：
   ```robot
   ${DEFAULT_CUACCT_CODE}    88888888
   ${DEFAULT_CUACCT_TYPE}    0
   ```
2. `Get Common Params` 使用专用变量而非占位生成
3. `Get Placeholder By Type` 增加 `CHAR(1)` 判断

### 2026-05-26: 断言逻辑修正

**问题**：删除必填字段后返回非-243003时，测试只打印日志不失败。

**修复**：`必填字段缺失` 关键字改为直接断言：
```robot
Should Be Equal As Integers    ${msg_code}    -243003    删除字段后API返回${msg_code}
```

### 2026-05-26: Evaluate变量引用语法错误

**问题**：`${is_common}=    Evaluate    str(${"${fix}"}) in [...]` 导致 `Variable '${"48"}' not found`

**根因**：RF的 `${"${fix}"}` 嵌套语法无效，RF变量在Evaluate中直接用 `$var` 引用

**修复**：
```robot
# 错误 ❌
${is_common}=    Evaluate    str(${"${fix}"}) in [...]

# 正确 ✅
${is_common}=    Evaluate    str($fix) in [...]
```

### 2026-05-26: CHAR(n)占位值长度溢出

**问题**：`CHAR(2)` 字段生成 `TEST_625`（8字符）导致1101长度溢出

**根因**：`Get Placeholder By Type` 只判断 `CHAR(1)`，其他 CHAR(n) 走默认分支生成 `TEST_` 前缀

**修复**：新增 `Get Char Placeholder` 关键字根据长度生成n个 `X`
```robot
Get Char Placeholder
    [Arguments]    ${col_type}
    ${len_str}=    Evaluate    str($col_type).split('(')[1].split(')')[0]
    ${maxlen}=    Convert To Integer    ${len_str}
    ${result}=    Evaluate    'X' * ${maxlen}
    RETURN    ${result}
```

**判断逻辑**：
- `INTEGER/BIGINT/SMALLINT` → `1`
- `CHAR(1)` → `0`
- `CHAR(n)` → `X...X` (n个)
- `VARCHAR(n)` → `TEST_XXX` 截断到n位
- `DATETIME/TIMESTAMP` → `20260520`
- `DECIMAL/CPRICE/CPRICE4` → `100.0`

### 2026-05-26: 固定入参与业务字段FIX重叠导致Remove失败

**问题**：8992（查询行数）以'8'开头被分到fixpram，但测试用例尝试从unfixpram删除它

**根因**：`Call Api By Func Id With Remove` 用 `str(k).startswith('8')` 分割字段，但8992是业务字段不是固定入参

**修复**：使用 Python 多值 Evaluate 表达式，基于显式固定入参列表判断，不产生中间变量日志（详见 `references/rf-evaluate-logging.md`）：
```robot
${fixpram}    ${unfixpram}=    Evaluate    (
    {k: v for k, v in $params_dict.items() if str(k) in ['8810','8811','8812','8813','8814','8815','8816','8821','8823','8826','8920']},
    {k: v for k, v in $params_dict.items() if str(k) not in ['8810','8811','8812','8813','8814','8815','8816','8821','8823','8826','8920']}
)
```

### 2026-05-26: Get All Base Params合并时覆盖固定入参

**问题**：`Get All Base Params` 先调 `Get Common Params` 得到固定入参，又调 `Get Interface` 遍历字段时重新赋值，导致固定入参被占位值覆盖

**修复**：遍历字段时跳过固定入参FIX域：
```robot
FOR    ${en}    IN    @{in_list}
    ${fix}=    Get From Dictionary    ${field_map}    ${en}
    ${is_common}=    Evaluate    str($fix) in ['8810', '8811', '8812', '8813', '8814', '8815', '8816', '8821', '8823', '8826', '8920']
    Continue For Loop If    ${is_common}
    ${typ}=    Get From Dictionary    ${type_map}    ${fix}
    ${ph}=    Get Placeholder By Type    ${fix}    ${typ}
    Set To Dictionary    ${params}    ${fix}    ${ph}
END
```

> **用户偏好**：`Get All Base Params` 中的 `is_common` 判断用于跳过固定入参，但用户明确要求删除 FOR 循环内任何调试日志（包括 `${is_common}` 变量的 INFO 输出）。如需避免日志，使用上面的多值 Evaluate 方案替代 FOR 循环。
