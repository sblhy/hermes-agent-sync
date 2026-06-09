# 转发测试业务用例模式

## 验证成功的真实参数（10388101→12000030 普通单委托）

### 固定入参（来自 Get Common Params + 手动覆盖）

| FIX | 值 | 说明 |
|-----|-----|------|
| 8810 | 1010010088 | 操作用户代码（真实客户号） |
| 8811 | 1 | 操作用户角色 |
| 8812 | PC | 操作站点 |
| 8813 | F | 操作渠道 |
| 8814 | (空) | 会话凭证 |
| 8815 | 10388101 | 功能代码 |
| 8821 | 101 | 操作机构 |
| 8826 | 0 | 账户类型→资金账号类型 |
| 8920 | 1010010088 | 资产账户→资金账户（使用 ${DEFAULT_CUACCT_CODE}） |

### 业务入参（已验证可成功下单）

| FIX | 值 | 说明 |
|-----|-----|------|
| 8920 | 1010010088 | 资产账户→资金账户 |
| 8826 | 0 | 账户类型→资金账号类型 |
| 8827 | 8110 | 委托来源 |
| 8902 | 1010010088 | 客户代码→客户号 |
| 448 | A100022290 | 证券账户 |
| 207 | 1 | 交易所→市场标识(1=上海) |
| 625 | 10 | 交易板块(10=上海A股) |
| 8842 | 100 | 证券业务 |
| 40 | 100 | 业务行为→委托类型 |
| 48 | 600000 | 品种代码→证券代码 |
| 38 | 1000 | 委托数量→订单数量 |
| 44 | 9.35 | 委托价格 |
| 8970 | 1 | 价格类型 |
| 9101 | 0 | 属性代码→策略编码(0=普通单) |

## 成功响应结构

```python
{'msgcode': 0, 'body': [{'9101': '0', '8826': '0', '8920': '1010010088',
  '48': '600000', '9103': '1', '8845': '103547947',
  '8834': '20260529', '8844': '0', '9107': '1000000003',
  '9106': '0', '66': '0'}]}
```

关键出参字段（12000030 out_list）：

| FIX | 说明 |
|-----|------|
| 60000 | 错误代码 |
| 60170 | 错误信息 |
| 60001 | 委托批号 |
| 60025 | 资金账户 |
| 75 | 合同编号 |
| 10059 | 确认时间 |
| 10060 | 确认日期 |
| 60164 | 股东代码 |
| 60006 | 证券代码 |
| 10025 | 资金账户 |
| 60173 | 资金账号类型 |
| 60134 | 策略编码 |
| 60193 | 订单数量 |
| 60194 | 订单价格 |
| 60192 | 委托价格 |
| 10008 | 交易日期 |
| 58 | 备注 |

## 断言模式

```robot
# 正常下单
${fixpram}=    Get 10388101 Success Params
${unfixpram}=    Get 10388101 Success Biz Params
${server}=    common.Create Server Dict
${ret}=    Ma Cli Call Test    ${server}    10388101    ${fixpram}    ${unfixpram}    B    B
${msgcode}=    Get From Dictionary    ${ret}    msgcode
Should Be Equal As Integers    ${msgcode}    0

# 验证出参结构（msgcode=0 时无 msgtext，有 body）
${body}=    Get From Dictionary    ${ret}    body
${first}=    Get From List    ${body}    0
Dictionary Should Contain Key    ${first}    9107    缺少客户订单号
Dictionary Should Contain Key    ${first}    66      缺少委托批号

# 出参结构完整校验（inline 方式，12000030 为例）
${actual_keys}=    Create List
${body}=    Get From Dictionary    ${ret}    body
${first}=    Get From List    ${body}    0
FOR    ${key}    IN    @{first}
    Append To List    ${actual_keys}    ${key}
END
${out_list}=    Create List
Append To List    ${out_list}    60000
Append To List    ${out_list}    60170
...
FOR    ${actual_fix}    IN    @{actual_keys}
    ${found}=    Evaluate    str(${actual_fix}) in ${out_list}
    Run Keyword If    not ${found}    Fail    出参字段${SPACE}${actual_fix}${SPACE}不在接口定义中
END
```

## 适配器转发接口入参验证失效字段

以下字段在适配器转发接口中删除后**不会**返回 `-243003`（适配器自动补偿），入参验证测试不应覆盖这些字段：

| 字段 | 原因 |
|------|------|
| 8920 | 适配器 fixpram 自动填充 |
| 8826 | 适配器 fixpram 自动填充 |
| 8902 | 适配器自动映射 |
| 207 | 适配器自动映射 |
| 9102 | 适配器 fixpram 自动填充 |
| 8813 | 适配器 fixpram 自动填充 |
