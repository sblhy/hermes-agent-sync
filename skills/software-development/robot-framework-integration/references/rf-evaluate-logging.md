# RF Evaluate 中间变量日志问题

## 问题

Robot Framework 中使用 `${var}= Evaluate ...` 语法时，RF 会自动将变量赋值结果打印为 INFO 日志：

```
20260526 21:22:42.402 :  INFO : ${is_common} = True
20260526 21:22:42.403 :  INFO : ${is_common} = False
```

即使是在 FOR 循环中的中间变量也会每轮打印一次，导致日志刷屏。

## 根因

RF 的变量赋值关键字（如 `Set Variable`、`Evaluate`）在执行后会记录变量值作为 INFO 日志。这是 RF 的默认行为，不是关键字本身的 `Log` 语句。

## 解决方案

### 方案1：用 Python 多值解包替代 FOR 循环（推荐）

```robot
# 错误 ❌ — 每个 ${is_common} 都会打印 INFO 日志
${common_fixes}=    Create List    8810    8811    8812    8813    8814    8815    8816    8821    8823    8826    8920
FOR    ${k}    ${v}    IN    &{params_dict}
    ${is_common}=    Evaluate    str($k) in $common_fixes
    IF    ${is_common}
        Set To Dictionary    ${fixpram}    ${k}    ${v}
    ELSE
        Set To Dictionary    ${unfixpram}    ${k}    ${v}
    END
END

# 正确 ✅ — 一行Evaluate完成分割，无中间变量日志
${fixpram}    ${unfixpram}=    Evaluate    (
    {k: v for k, v in $params_dict.items() if str(k) in ['8810','8811','8812','8813','8814','8815','8816','8821','8823','8826','8920']},
    {k: v for k, v in $params_dict.items() if str(k) not in ['8810','8811','8812','8813','8814','8815','8816','8821','8823','8826','8920']}
)
```

### 方案2：用 Evaluate 重新构建字典（仅当过滤条件不引用RF变量）

⚠️ **警告**：如果过滤条件引用了 Robot Framework 变量（如 `${remove_fix_id}`），Evaluate 中的 `$remove_fix_id` 会被当作 Python 字面值查找，导致 `NameError: name 'RF_VAR_remove_fix_id' is not defined`。

```robot
# 正确 ✅ — 使用RF关键字删除字典key（引用了RF变量，必须用关键字）
Remove From Dictionary    ${unfixpram}    ${remove_fix_id}

# 错误 ❌ — Evaluate中引用RF变量会失败
${unfixpram}=    Evaluate    dict({k: v for k, v in $unfixpram.items() if k != $remove_fix_id})
# NameError: name 'RF_VAR_remove_fix_id' is not defined
```

适用场景：只有当过滤条件**不涉及 RF 变量**时，才用 Evaluate 重建字典。

### 方案3：确认被调用的子关键字无日志

如果必须用 FOR 循环，确保被调用的关键字（如 `Get Placeholder By Type`）内部没有调试日志输出。

## 适用场景

| 场景 | 推荐方案 |
|------|----------|
| 字典分割（fixpram/unfixpram） | 方案1（多值Evaluate） |
| 从字典删除key（涉及RF变量） | `Remove From Dictionary` 关键字 |
| 从字典删除key（不涉及RF变量） | 方案2（Evaluate重建） |
| FOR循环遍历字段 | 确保子关键字无日志 |

## 错误回顾

本次修复涉及的关键字：
- `Call Api By Func Id` — 分割固定入参和业务参数
- `Call Api By Func Id With Remove` — 分割 + 删除字段
- `Call Api By Func Id With Empty` — 分割 + 设置空值

历史修复：
- 2026-05-26: `Get All Base Params` 中 `is_common` 判断用于跳过固定入参，但用户讨厌 FOR 循环内任何调试日志 → 改用方案1
- 2026-05-26: `Call Api By Func Id With Remove` 中尝试用 Evaluate 删除 key，因引用 RF 变量 `${remove_fix_id}` 导致 `NameError` → 改用 `Remove From Dictionary` 关键字

## 禁止模式

```robot
# 永远不要在FOR循环内使用带中间变量的调试模式
FOR    ${item}    IN    @{items}
    ${is_xxx}=    Evaluate    ...    # 每轮打印一次日志
    ${result}=    Run Keyword    ...  # 如果关键字内部有日志也无法避免
    Log    ${is_xxx}              # 显式日志
END

# 永远不要在Evaluate中引用RF变量（作为过滤条件时）
${result}=    Evaluate    dict({k: v for k, v in $dict.items() if k != $rf_variable})
# 会导致 NameError: name 'RF_VAR_rf_variable' is not defined
```
