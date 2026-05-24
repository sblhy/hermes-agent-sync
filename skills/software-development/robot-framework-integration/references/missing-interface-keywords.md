# Missing `Get Interface N` Keywords — Case Study: 12000020 / 12000021

## Problem

Test suite has 76 `.robot` files. When a test file references an interface that has no entry in `field_definitions.robot`, Robot Framework throws:

```
No keyword with name 'Get Interface 12xxxxx' found
```

## Root Causes

1. **接口无XML文档**: 12000020 (外部普通单委托) 和 12000021 (外部普通单撤单) 不在任何 KSMP/SES XML 文档中
2. **接口属于 MaCliApiTest 内部协议**: 这类接口的字段定义需要从测试用例本身反推

## Solution: Manually Construct `Get Interface N`

### 数据来源 (按优先级)

1. 从目标 `.robot` 测试用例文件提取所有字段的 `英文名` + `中文名`
2. 从 `field_definitions.robot` 中已有 363 个字段 FIX ID 映射查找 FIX ID
3. 类型和必填参考相邻类似接口或同类业务接口

### 关键字模板 (Tab缩进)

```
Get Interface N
    [Documentation]  功能号: 12xxxxx
    ${field_map}=    Create Dictionary    英文名1    FIX_ID1    英文名2    FIX_ID2    ...
    ${cn_map}=       Create Dictionary    英文名1    中文名1    英文名2    中文名2    ...
    ${type_map}=     Create Dictionary    英文名1    类型1    英文名2    类型2    ...
    ${in_list}=      Create List    英文名1    英文名2    ...
    ${req_list}=     Create List    英文名1    ...    # 必填
    RETURN    ${field_map}    ${cn_map}    ${type_map}    ${in_list}    ${req_list}
```

### 插入位置

`field_definitions.robot` 文件末尾，最后一个 `RETURN` 之后。

### 格式验证

```python
# 验证每行缩进是Tab而非空格
line[:1] == b'\t'  # True = 正确
```

## 服务器返回码语义 (KSMP/SES)

| 返回码 | 含义 |
|--------|------|
| `-243003` | 必填字段缺失 |
| `-243002` | 字段类型/格式错误 |
| `-243001` | 字段长度错误 |
| `2101` | **非授权功能号** — 接口在服务器端未注册/授权，与测试用例质量无关 |

**重要**: 不同必填字段缺失时，服务器可能返回 `-243002` 而非 `-243003`，取决于字段校验顺序。

## 实录 (May 24 2026)

- **12000020**: 70测试全部返回 `2101 非授权功能号` → 接口未在服务器授权
- **12000021**: 17测试，13通过，4失败
  - 2个: `cash_acct` / `cash_acct_type` 缺失时期望 -243003，实际 -243002
  - 2个: `strategy_no` 列为非必填但服务器视为必填（返回 -243003）
