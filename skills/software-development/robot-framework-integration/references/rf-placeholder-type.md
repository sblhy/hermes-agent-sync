# RF 字段占位值生成

## 问题

`Get Placeholder By Type` 根据字段类型生成占位测试值，但原实现未正确处理 `CHAR(n)` 类型，导致生成的值超出长度限制。

## 类型处理规则

| 类型 | 占位值 | 示例 |
|------|--------|------|
| `INTEGER` / `BIGINT` / `SMALLINT` | `1` | `1` |
| `CHAR(1)` | 单字符 | `0` |
| `CHAR(n)` n>1 | n个 `X` | `CHAR(2)` → `XX` |
| `VARCHAR(n)` | `TEST_${fix_id}`（截断到n） | `TEST_48` |
| `DATETIME` / `TIMESTAMP` | `20260520` | |
| `DECIMAL` / `CPRICE` / `CPRICE4` | `100.0` | |
| 其他（默认） | `TEST_${fix_id}` | |

## 错误示例

```robot
# 错误：CHAR(2) 生成了 TEST_625（8字符），导致API返回"长度溢出"
${raw}=    Set Variable    TEST_${fix_id}
```

## 正确实现

```robot
Get Placeholder By Type
    [Arguments]    ${fix_id}    ${col_type}
    ${typ_upper}=    Evaluate    str($col_type).upper()
    ${is_integer}=    Evaluate    $typ_upper in ('INTEGER','BIGINT','SMALLINT')
    ${is_char1}=    Evaluate    $typ_upper == 'CHAR(1)'
    ${is_varchar}=    Evaluate    $typ_upper.startswith('VARCHAR(')
    ${is_char}=    Evaluate    $typ_upper.startswith('CHAR(') and not $is_char1
    ${raw}=    Run Keyword If    $is_integer    Set Variable    1
    ...    ELSE IF    $is_char1    Set Variable    0
    ...    ELSE IF    $is_char    Get Char Placeholder    ${typ_upper}
    ...    ELSE IF    $typ_upper in ('DATETIME','TIMESTAMP')    Set Variable    20260520
    ...    ELSE IF    $typ_upper in ('DECIMAL','CPRICE','CPRICE4')    Set Variable    100.0
    ...    ELSE    Set Variable    TEST_${fix_id}
    ${ph}=    Run Keyword If    $is_varchar    Truncate Varchar    ${raw}    ${typ_upper}
    ...    ELSE    Set Variable    ${raw}
    RETURN    ${ph}

Get Char Placeholder
    [Arguments]    ${col_type}
    ${len_str}=    Evaluate    str($col_type).split('(')[1].split(')')[0]
    ${maxlen}=    Convert To Integer    ${len_str}
    ${result}=    Evaluate    'X' * ${maxlen}
    RETURN    ${result}

Truncate Varchar
    [Arguments]    ${value}    ${col_type}
    ${len_str}=    Evaluate    str($col_type).split('(')[1].split(')')[0]
    ${maxlen}=    Convert To Integer    ${len_str}
    ${result}=    Evaluate    str($value)[:${maxlen}]
    RETURN    ${result}
```

## 关键点

1. `CHAR(1)` 单独处理（返回 `0`），不走 `Get Char Placeholder`
2. `CHAR(n)` n>1 用 `Get Char Placeholder` 生成 n 个 `X`
3. `VARCHAR` 先用 `TEST_${fix_id}` 生成，再用 `Truncate Varchar` 截断到长度限制
