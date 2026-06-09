# KCOS→KSMP 转发接口测试用例生成模式

## 核心问题
转发接口测试需要验证：当老接口字段被删除时，转发到新接口后新接口返回 `-243003` 且 `msgtext` 包含字段**中文名**。

## 关键字选择

### 错误做法
```robot
${params}=    Get Protocol Only Params    ${func_id}    # 只返回头域，无业务字段
```
`Get Protocol Only Params` 只返回头域字段（8810, 8811, 8812...），不包含业务字段。split 后 `unfixpram` 为空。

### 正确做法
```robot
${params}=    Get All Base Params    ${func_id}
```
`Get All Base Params` 调用 `Get Interface ${func_id}` 获取字段定义，为每个入参字段设置占位值，返回包含完整业务字段的参数。

## fixpram / unfixpram 分割逻辑

`Call Api By Func Id With Remove` 内部逻辑：
```python
${split}=    Evaluate    (
    {k: v for k, v in $params_dict.items() if str(k).startswith('8')},  # fixpram: 以'8'开头
    {k: v for k, v in $params_dict.items() if not str(k).startswith('8')}  # unfixpram: 不以'8'开头
)
```

- **以 '8' 开头的字段** → `fixpram`（协议头域）
- **不以 '8' 开头的字段** → `unfixpram`（业务字段）

业务字段如 9080, 8992, 8920 等都会被拆分到 `unfixpram`。

## 测试用例生成流程

1. 读取 Excel 转换文件（【中金财富】新策略平台接口转换_*.xlsx）
2. 读取 XML 字段定义（KS4_SES_策略业务接口.xml），提取新接口的**必填字段**
3. 按新接口必填字段过滤 Excel 映射，只保留有**老平台 FIX 域映射**的字段
4. 为每个匹配生成测试用例

```python
# 过滤条件
if m['new_fix'] in xml_required and m['old_fix']:
    # old_fix 为空说明没有老平台映射，跳过
    generate_test_case(...)
```

## 断言检查中文名

错误：
```robot
Should Contain    ${msg_text}    query_flag    # 检查英文代码 ❌
```

正确：
```robot
Should Contain    ${msg_text}    查询方向    # 检查字段中文名 ✓
```

## 生成的测试用例模板

```robot
*** Settings ***
Library           Collections
Library           String
Library           MaCliApiTest
Resource          common.robot

*** Test Cases ***
{old_func}_{new_func}_入参验证_{老字段中文名}_{老FIX}_to_{新字段中文名}_{新FIX}
    [Documentation]    验证{老字段中文名}(FIX:{老FIX})→{新字段中文名}(FIX:{新FIX})从unfixpram删除后新接口返回-243003
    [Tags]    forwarding    required_field
    ${params}=    Get All Base Params    {old_func}
    ${ret}=    Call Api By Func Id With Remove    {old_func}    ${params}    {老FIX}
    ${msg_code}=    Get From Dictionary    ${ret}    msgcode
    ${msg_text}=    Get From Dictionary    ${ret}    msgtext
    Log    msgcode=${msg_code}, msgtext=${msg_text}
    Run Keyword If    ${msg_code} == -243003    Should Contain    ${msg_text}    {新字段中文名}
    Run Keyword If    ${msg_code} != -243003    Log    新接口返回非-243003: ${msg_code}
```

## 文件位置
- Excel 转换文件：`E:\金证上海总部\中金财富新策略执行平台\【中金财富】新策略平台接口转换_*.xlsx`
- XML 字段定义：`E:\金证上海总部\malbmtest\MaCliApiTest\KS4_SES_策略业务接口.xml`
- 测试用例目录：`E:\金证上海总部\中金财富新策略执行平台\KSMP_SES_接口测试\robot_tests_win`
- common.robot：`E:\金证上海总部\中金财富新策略执行平台\KSMP_SES_接口测试\robot_tests_win\common.robot`
- field_definitions.robot：`E:\金证上海总部\中金财富新策略执行平台\KSMP_SES_接口测试\robot_tests_win\field_definitions.robot`

## 8个转发接口

| 老功能号 | 新功能号 | 说明 |
|---------|---------|------|
| 10388101 | 12000001 | 条件单委托 |
| 10388101 | 12000030 | 普通单委托 |
| 10388102 | 12000031 | 普通单撤单 |
| 10388120 | 12000007 | 策略启停 |
| 10388301 | 12001001 | 委托查询 |
| 10388301 | 12001003 | 委托查询（客户订单） |
| 10388312 | 12001005 | 成交查询 |
| 10388315 | 12001004 | 子委托查询 |

## 注意事项

1. **启停接口列结构特殊**：总列数15，列11存储新FIX域；其他sheet总列数13，新FIX域在列10
2. **XML 必填字段格式**：`required='√'` 或 `required='Y'`
3. **没有老平台映射的字段**：无法生成测试用例（如12001003的客户订单号FIX:60025、交易日期FIX:75）
