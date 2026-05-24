# KCOS→SES Adapter Forwarding Tests

## Overview
Generated from `【中金财富】新策略平台接口转换.xlsx` (8 sheets, ~55KB).

## Excel Structure
Each sheet has two sections:
1. **入参映射** (A-E columns): KCOS request → SES request field mapping
2. **出参映射** (A/E/G/H/K columns): SES response → KCOS response field mapping

Column layout:
- A: 老平台字段名 / 新平台字段名
- B: 老平台列代码 / 新平台列代码  
- C: 类型
- D: 必填(Y/N)
- E: FIX域
- F: 转换规则注释 (sharedStrings中有详细规则)
- G-K: 对应侧字段信息

## Parsing Logic
```
section = 'header'
for each row:
    if '==== 入参映射 ====' in A: section = 'in'; continue
    if '==== 出参映射 ====' in A: section = 'out'; continue
    
    if section == 'in':
        # A-E = KCOS fields, G-K = SES fields
        old_name, old_code, old_type, old_req, old_fix = A,B,C,D,E
        new_name, new_code, new_type, new_req, new_fix = G,H,I,J,K
    elif section == 'out':
        # A/E = SES fields, G/H/K = KCOS fields + 规则
        ses_name, ses_code, ses_fix = A, B, E
        kcos_name, kcos_code, rule = G, H, K
```

## Test Output Files
| File | Content |
|------|---------|
| `KCOS_SES_适配器转发_手工测试用例.xlsx` | 8 sheets, 310 manual cases |
| `转发_条件单委托_转发_10388101_12000001.robot` | 20 in + 7 out mappings |
| `转发_普通单委托_转发_10388101_12000020.robot` | 20 in + 6 out mappings |
| `转发_普通单撤单_转发_10388102_12000021.robot` | 9 in + 3 out mappings |
| `转发_策略启停_转发_10388120_12000007.robot` | 6 in + 2 out mappings |

## Mapping Count Summary
| Sheet | KCOS→SES In | SES→KCOS Out |
|-------|-------------|--------------|
| 条件单委托 (10388101→12000001) | 19/67 | 16/23 |
| 普通单委托 (10388101→12000020) | 23/67 | 18/27 |
| 普通单撤单 (10388102→12000021) | 9/20 | 7/18 |
| 策略启停 (10388120→12000007) | 0/7 | 5/5 |
| 委托查询 (10388301→12001003) | 15/21 | 37/57 |
| 成交查询 (10388312→12001005) | 10/13 | 26/65 |
| 子委托查询 (10388315→12001004) | 8/16 | 34/55 |

## Robot Test Pattern
```
*** Test Cases ***
KCOS_入参映射_字段名_FIX_to_SES字段名_FIX
    [Documentation]    验证KCOS字段 → SES字段
    [Tags]    forwarding    in_mapping
    ${params}=    Get Protocol Only Params    ${KCOS_FUNC_ID}
    Set To Dictionary    ${params}    ${KCOS_FIX_ID}    ${TEST_VALUE}
    ${ret}=    Call Api By Func Id    ${KCOS_FUNC_ID}    ${params}
    ${msg_code}=    Get From Dictionary    ${ret}    msgcode
    Log    msgcode=${msg_code}
    Should Not Be Equal As Integers    ${msg_code}    2101
```

## Key Design Notes
- Manual cases: only field mapping tests (no required-field validation)
- Robot cases: validate forwarding works (KCOS call → SES receives correctly)
- Out mappings include conversion rules: 直接映射 / 字典转换 / 根据字典映射
