# RF 6.x Evaluate 表达式与关键字模式

## 1. Evaluate 返回多个值

RF 6.x 支持从 Evaluate 返回多个值：

```robotframework
${fixpram}    ${unfixpram}=    Evaluate    ({k: v for k, v in $params_dict.items() if str(k) in ['8810','8811']}, {k: v for k, v in $params_dict.items() if str(k) not in ['8810','8811']})
```

**注意**：Python 字典推导式中 `$params_dict` 是 RF 变量引用，RF 会将其替换为实际值后传给 Python。

## 2. 避免 Evaluate 中使用 RF 变量引用（动态值）

**问题代码**：
```robotframework
${unfixpram}=    Evaluate    dict({k: v for k, v in $unfixpram.items() if k != $remove_fix_id})
```
→ `NameError: name 'RF_VAR_remove_fix_id' is not defined`

**正确做法**：用关键字替代 Evaluate 中的动态过滤条件
```robotframework
Remove From Dictionary    ${unfixpram}    ${remove_fix_id}
```

## 3. IF/END 块中避免复杂表达式

RF 6.x IF/END 块中的 Evaluate 表达式有变量作用域问题：
```robotframework
# 错误 - NameError
IF    ${{${msg_code} == -1}}    Fail    ...
```

**正确做法**：用 `Run Keyword If` 单行
```robotframework
Run Keyword If    $msg_code == -1    Fail    msg_code is -1
```

## 4. 循环中的条件跳过

用 `Continue For Loop If` 而非 IF/END 块：
```robotframework
${skip_fixes}=    Create List    8810    8811    8812    8813    8814    8815    8816    8821    8823    8826    8920
FOR    ${k}    ${v}    IN    &{params_dict}
    ${is_skip}=    Evaluate    str($k) in $skip_fixes
    Continue For Loop If    ${is_skip}
    ...
END
```

## 5. 避免中间变量日志

```robotframework
# 错误 - 每次循环打印日志
${is_common}=    Evaluate    str($k) in $common_fixes
IF    ${is_common}    ...

# 正确 - 无日志输出
${fixpram}    ${unfixpram}=    Evaluate    (...)
```

## 6. 占位值长度必须匹配字段类型

| 类型 | 占位值 | 示例 |
|------|--------|------|
| CHAR(1) | 单字符 | `0` |
| CHAR(2) | 2字符 | `SH`（有效交易板块）, `XX`（无效） |
| VARCHAR(30) | TEST_前缀 | `TEST_625` |
| INTEGER | `1` | - |

**常见有效交易板块代码**：SH, SZ（而非 `XX`）

## 7. Get All Base Params 必须跳过固定入参

```robotframework
Get All Base Params
    [Arguments]    ${func_id}
    ${params}=    Get Common Params    ${func_id}    # 固定入参有正确值
    ${res}=    Run Keyword    Get Interface ${func_id}
    ...
    ${skip_fixes}=    Create List    8810    8811    8812    8813    8814    8815    8816    8821    8823    8826    8920
    FOR    ${en}    IN    @{in_list}
        ${fix}=    Get From Dictionary    ${field_map}    ${en}
        ${is_skip}=    Evaluate    str($fix) in $skip_fixes
        Continue For Loop If    ${is_skip}    # 避免覆盖固定入参的正确值
        ...
    END
```

## 8. 测试用例去重

同一 .robot 文件中测试用例名不能重复：
```robotframework
*** Test Cases ***
重复名    # 删除重复
重复名    # 删除重复
```
