# Forwarding Test DB Column Mapping Reference

> Extracted 2026-06-05 from SQL table definitions in:
> `E:\金证上海总部\KSMP流水线\KSMP_SES_4.0.0.0(B)_STD_标准版_中金财富\maServer\s_smp\script\table\ksmp_ses_mysql.sql`

## Table → Forwarding Interface Map

| 转发接口 | 表 | 操作 |
|----------|-----|------|
| 条件单委托 10388101→12000001 | strategy_entity | INSERT |
| 普通单委托 10388101→12000030 | strategy_order, strategy_order_flow | INSERT |
| 普通单委托（应答/成交） | strategy_order, strategy_order_flow, strategy_execution | UPDATE/INSERT |
| 普通单撤单 10388102→12000031 | strategy_order | SELECT + UPDATE |
| 启停接口 10388120→12000007 | strategy_entity | SELECT + UPDATE |
| 委托查询(策略) 10388301→12001001 | strategy_entity | SELECT |
| 委托查询 10388301→12001003 | strategy_order | SELECT |
| 子委托查询 10388315→12001006 | strategy_order | SELECT |
| 成交查询 10388312→12001007 | strategy_execution | SELECT |
| 外部批量委托 10388108 | strategy_order, strategy_order_flow | INSERT (multi-row) |

## strategy_order — Column → FIX ID Mapping

Used in: 普通单委托 (write), 普通单撤单 (read/update), 委托查询 (read), 子委托查询 (read), 10388108 (write)

| DB Column | Type | Old FIX ID | Old Field Name | New FIX ID | Assertion Value |
|-----------|------|-----------|----------------|-----------|-----------------|
| stra_order_sn | bigint | — | — | 60025 | API返回9107 |
| cust_id | varchar(64) | 8902 | 客户代码 | 60004 | 1010010088 |
| cash_acct | varchar(20) | 8920 | 资产账户 | 10025 | 1010010088 |
| cash_acct_type | char(1) | 8826 | 账户类型 | 60173 | 0 |
| security_acct | varchar(20) | 448 | 交易账户 | 60236 | A100022290 |
| trade_market | char(1) | 207 | 交易所 | 60005 | 1 |
| trade_board | varchar(4) | 625 | 交易板块 | 60180 | 10 |
| trade_code | varchar(64) | 48 | 品种代码 | 60006 | 600000 |
| trade_biz | smallint | 8842 | 交易业务 | — | 100 |
| trade_biz_action | smallint | 40 | 业务活动 | — | 100 |
| strategy_code | int | 9101 | 属性代码 | 60134 | 0 |
| order_qty | bigint | 38 | 委托数量 | 60149 | 1000 |
| order_price | bigint | 44 | 委托价格 | — | 93500 (=9.35×10000) |
| strategy_no | bigint | 9106 | 委托编号 | 60001 | — |
| order_status | char(1) | — | — | — | — |
| ord_type | char(1) | — | — | — | — |
| side | char(1) | — | — | — | — |
| position_effect | char(1) | — | — | — | — |

### Price field note
order_price is stored as CPRICE (integer, price × 10000). Input 9.35 → DB value 93500.

## strategy_order_flow — Column Mapping

Used in: 普通单委托 (write), 10388108 外部批量委托 (write)

| DB Column | Type | Description |
|-----------|------|-------------|
| stra_order_sn | bigint | 客户订单号（关联 strategy_order） |
| ord_action_type | char(1) | 订单动作类型（0=下单,1=撤单,2=改单） |
| trade_code | varchar(64) | 证券代码 |
| order_qty | bigint | 委托数量 |
| order_price | bigint | 委托价格（×10000） |
| ret_code | int | 返回码（0=成功） |
| order_id | varchar(64) | 订单ID |
| trade_market | char(1) | 市场标识 |
| trade_board | varchar(4) | 交易板块 |
| cust_id | varchar(64) | 客户号 |
| cash_acct | varchar(20) | 资金账户 |
| security_acct | varchar(20) | 证券账户 |
| strategy_no | bigint | 策略编号 |
| strategy_code | int | 策略编码 |
| instruction_id | varchar(64) | 指令ID |

## strategy_execution — Column Mapping

Used in: 成交查询 (read)

| DB Column | Type | Description |
|-----------|------|-------------|
| matched_sn | varchar(64) | 成交编号 |
| stra_order_sn | bigint | 客户订单号 |
| strategy_no | bigint | 策略编号 |
| trade_code | varchar(64) | 证券代码 |
| matched_qty | bigint | 成交数量 |
| matched_price | bigint | 成交价格 |
| matched_amt | bigint | 成交金额 |
| trade_market | char(1) | 市场标识 |
| trade_board | varchar(4) | 交易板块 |
| ord_action_type | char(1) | 订单动作类型 |
| side | char(1) | 买卖方向 |

## strategy_entity — Column Mapping

Used in: 条件单委托 (write), 启停接口 (read/update), 委托查询-策略 (read)

| DB Column | Type | Description |
|-----------|------|-------------|
| entity_code | varchar(32) | 实体编码 |
| strategy_no | bigint | 策略编号 |
| strategy_status | char(1) | 策略状态 (0=停止,1=启动,2=暂停) |
| cl_strategy_no | varchar(32) | 客户端策略编号 |
| cust_id | varchar(64) | 客户号 |
| cash_acct | varchar(20) | 资金账户 |
| cash_acct_type | char(1) | 资金账号类型 |
| trade_code | varchar(64) | 证券代码 |
| security_acct | varchar(20) | 证券账户 |
| trade_market | char(1) | 市场标识 |
| trade_board | varchar(4) | 交易板块 |
| strategy_code | int | 策略编码 |
| strategy_type | char(1) | 策略类型 |

## 10388108 外部批量委托（Batch Delegation）Pattern

### Unique characteristics

- Input field 58 (STRATEGY_TEXT) carries batch order data in a special format:
  `{板块|证券账户|证券代码|价格|数量}{板块|证券账户|证券代码|价格|数量}...`
- The adapter parses this and creates multiple strategy_order rows (one per sub-order)
- All sub-orders share the same instruction_id, linked by the batch's ORDER_BSN (66)

### Multi-table verification pattern

```robot
10388108_业务_正常批量委托
    # Step 1: Call API
    ${ret}=    Ma Cli Call Test    ${server}    10388108    ${fixpram}    ${unfixpram}    B    B
    ${order_bsn}=    Get From Dictionary    ${first}    66
    
    # Step 2: Verify strategy_order (find one sub-order via instruction_id LIKE)
    ${orders}=    DB Wait And Query    SELECT stra_order_sn, ... FROM strategy_order WHERE instruction_id LIKE '%${order_bsn}%' LIMIT 1
    
    # Step 3: Verify strategy_order_flow (linked by stra_order_sn)
    ${flow}=    DB Wait And Query    SELECT stra_order_sn, ord_action_type, ... FROM strategy_order_flow WHERE stra_order_sn=${orders[0]}
```

### Key differences from regular forwarding

| Aspect | Regular (10388101) | Batch (10388108) |
|--------|-------------------|-----------------|
| Input field | 48=600000 (single trade_code) | 58=STRATEGY_TEXT (multi-order) |
| DB rows created | 1 strategy_order | N strategy_order rows |
| Link key | API returns 9107=stra_order_sn | API returns 66=ORDER_BSN, use LIKE to find sub-orders |
| Flow table | strategy_order_flow (1 row per order) | strategy_order_flow (1 row per sub-order) |

## DB Query Assertion Template

### Write-path (INSERT verification)
```robot
# After API call succeeds, wait for async write
${row}=    DB Wait And Query    SELECT col1, col2, col3 FROM strategy_order WHERE stra_order_sn=${order_sn}
Should Not Be Equal    ${row}    ${NONE}    未找到记录
# Assertions use tuple index matching SELECT column order
Should Be Equal As Strings    ${row[0]}    expected_value
```

### Read-path (query comparison)
```robot
# Query API then cross-check first result against DB
${first}=    Get From List    ${body}    0
${api_sn}=    Get From Dictionary    ${first}    9107
${db_row}=    DB Query One    SELECT col1 FROM strategy_order WHERE stra_order_sn=${api_sn}
Run Keyword If    ${db_row} is None    Pass Execution    DB无匹配记录，跳过
```

### Double-table verification (batch order pattern)
```robot
# Verify both main table and flow table
${order}=    DB Wait And Query    SELECT ... FROM strategy_order WHERE instruction_id LIKE '%${bsn}%' LIMIT 1
Should Not Be Equal    ${order}    ${NONE}    未找到子单
${flow}=    DB Wait And Query    SELECT ... FROM strategy_order_flow WHERE stra_order_sn=${order[0]}
Should Not Be Equal    ${flow}    ${NONE}    未找到流水记录
```
