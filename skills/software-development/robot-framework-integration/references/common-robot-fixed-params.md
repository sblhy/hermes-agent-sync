# Common.robot 固定入参与占位值规范

## 固定入参定义（Get Common Params）

| FIX域 | 字段名 | 类型 | 值 | 说明 |
|-------|--------|------|-----|------|
| 8810 | 操作用户代码 | VARCHAR(32) | 8888 | |
| 8811 | 操作用户角色 | CHAR(1) | 1 | '1':客户 '2':柜员 |
| 8812 | 操作站点 | VARCHAR(256) | PC | 格式:PC;IIP=... |
| 8813 | 操作渠道 | CHAR(1) | 0 | '0':柜台 |
| 8814 | 会话凭证 | VARCHAR(128) | 0 | |
| 8815 | 功能代码 | VARCHAR(16) | ${func_id} | 动态传入 |
| 8816 | 调用时间 | VARCHAR(32) | YYYY-MM-DD HH24:MI:SS.fff | 微秒精度 |
| 8821 | 操作机构 | SMALLINT | 101 | |
| 8823 | 服务渠道 | VARCHAR(8) | ${EMPTY} | 非必填 |
| 8826 | 账户类型 | CHAR(1) | ${DEFAULT_CUACCT_TYPE} | 变量赋值 |
| 8920 | 资产账户 | VARCHAR(16) | ${DEFAULT_CUACCT_CODE} | 变量赋值 |

## 变量定义

```robot
*** Variables ***
${HOST}           10.81.21.25
${PORT}           42000
${DEFAULT_CUACCT_CODE}    1010010088
${DEFAULT_CUACCT_TYPE}    0
```

## 占位值生成规则（Get Placeholder By Type）

| 类型 | 占位值 | 说明 |
|------|--------|------|
| INTEGER/BIGINT/SMALLINT | 1 | 数字 |
| CHAR(1) | 0 | 单字符 |
| VARCHAR(n) | TEST_FIXID (截断到n) | 测试前缀 |
| DATETIME/TIMESTAMP | 20260520 | 日期 |
| DECIMAL/CPRICE/CPRICE4 | 100.0 | 金额 |

### RF 6.x Evaluate表达式陷阱

```robot
# 错误：VARCHAR会被is_varchar判断为False
${is_varchar}=    Evaluate    $typ_upper.startswith('VARCHAR(')

# 正确：VARCHAR(16)应以startswith判断
${is_varchar}=    Evaluate    $typ_upper.startswith('VARCHAR(')
```

## Get All Base Params 中固定入参保护

固定入参字段（8800-8999）在FOR循环中被跳过，避免被占位值覆盖：

```robot
FOR    ${en}    IN    @{in_list}
    ${fix}=    Get From Dictionary    ${field_map}    ${en}
    ${fix_int}=    Convert To Integer    ${fix}
    ${is_common}=    Evaluate    8800 <= ${fix_int} <= 8999
    Continue For Loop If    ${is_common}
    ...
END
```

## 断言逻辑规范

**删除必填字段测试**：
```robot
${ret}=    Call Api By Func Id With Remove    ${func_id}    ${params}    ${fix_id}
${msg_code}=    Get From Dictionary    ${ret}    msgcode
${msg_text}=    Get From Dictionary    ${ret}    msgtext
# 正确：直接断言，非-243003时失败
Should Be Equal As Integers    ${msg_code}    -243003    删除字段后API返回${msg_code}
Should Contain    ${msg_text}    ${cn_name}

# 错误：Run Keyword If + Log — 非-243003时不失败
Run Keyword If    ${msg_code} == -243003    Should Contain    ${msg_text}    xxx
Run Keyword If    ${msg_code} != -243003    Log    新接口返回非-243003
```

## 时间戳生成

```robot
Get Current Timestamp
    ${result}=    Evaluate    __import__('datetime').datetime.now().strftime('%Y-%m-%d %H:%M:%S.%f')[:-3]
    RETURN    ${result}
```

不要使用 `Get Current Date`（需要DateTime库），直接用Python Evaluate。
