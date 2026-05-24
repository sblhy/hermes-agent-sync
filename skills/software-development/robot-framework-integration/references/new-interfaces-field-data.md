# 36 Missing Interface Field Data (from docx, May 2026)

Source: `KS4_SES_策略业务接口.docx`
Use this data directly when generating test cases — do NOT re-parse the docx.

Format per field: `(field_cn, field_en, required_X_or_blank, FIX_ID)`

---

## 12000005 策略改单 (18 fields, 13 required)

| field_en | field_cn | req | FIX |
|----------|-----------|-----|-----|
| cust_id | 客户号 | | 60004 |
| strategy_no | 策略编号 | X | 60001 |
| cl_strategy_no | 客户端策略编号 | X | 60000 |
| cash_acct | 资金账户 | | 10025 |
| cash_acct_type | 资金账号类型 | X | 60173 |
| channel | 委托方式 | X | 60003 |
| strategy_code | 策略编码 | | 60134 |
| strategy_param | 策略参数 | X | 60163 |
| beg_time | 起始时间 | | 60009 |
| end_time | 结束时间 | | 60147 |
| start_date | 开始日期 | X | 60148 |
| over_date | 结束日期 | X | 60010 |
| cli_reference_1 | 预留信息1 | X | 60193 |
| cli_reference_2 | 预留信息2 | X | 60194 |
| cli_reference_3 | 预留信息3 | X | 60192 |
| cli_reference_4 | 预留信息4 | X | 60197 |
| cli_reference_5 | 预留信息5 | X | 60198 |
| client_remark | 留痕信息 | X | 60031 |

---

## 12000007 策略启停 (8 fields, 4 required)

| field_en | field_cn | req | FIX |
|----------|-----------|-----|-----|
| cust_id | 客户号 | | 60004 |
| strategy_code | 策略编码 | | 60134 |
| strategy_no | 策略编号 | X | 60001 |
| cl_strategy_no | 客户端策略编号 | X | 60000 |
| cash_acct | 资金账户 | | 10025 |
| cash_acct_type | 资金账号类型 | X | 60173 |
| switch_type | 启停类型 | | 60113 |
| client_remark | 留痕信息 | X | 60031 |

---

## 12000009 策略撤子单 (9 fields, 5 required)

| field_en | field_cn | req | FIX |
|----------|-----------|-----|-----|
| cust_id | 客户号 | | 60004 |
| strategy_code | 策略编码 | | 60134 |
| strategy_no | 策略编号 | X | 60001 |
| cl_strategy_no | 客户端策略编号 | X | 60000 |
| cash_acct | 资产账户 | | 10025 |
| cash_acct_type | 账户类型 | X | 60173 |
| stra_order_sn | 客户订单号 | X | 60025 |
| order_id | 订单号 | X | 37 |
| cancel_type | 撤单类型 | | 60050 |

---

## 12000031 外部普通单撤单 (4 fields, 3 required)

| field_en | field_cn | req | FIX |
|----------|-----------|-----|-----|
| cash_acct | 资产账户 | | 10025 |
| cash_acct_type | 账户类型 | X | 60173 |
| stra_order_sn | 客户订单号 | X | 60025 |
| order_id | 柜台订单号 | X | 37 |

---

## 12000033 外部普通单应答 (11 fields, 7 required)

| field_en | field_cn | req | FIX |
|----------|-----------|-----|-----|
| strategy_no | 策略编号 | | 60001 |
| stra_order_sn | 客户订单号 | | 60025 |
| order_id | 柜台订单号 | X | 37 |
| cust_id | 客户号 | | 60004 |
| security_acct | 证券账户 | X | 60236 |
| occur_date | 发生日期 | X | 10059 |
| occur_time | 发生时间 | X | 10060 |
| trade_date | 交易日期 | X | 75 |
| order_status | 订单状态 | X | 60027 |
| ret_code | 返回代码 | | 10008 |
| ret_info | 返回信息 | X | 60032 |

---

## 12001004 委托查询 (11 fields, 6 required)

| field_en | field_cn | req | FIX |
|----------|-----------|-----|-----|
| cash_acct | 资金账户 | | 10025 |
| cash_acct_type | 资金账号类型 | | 60173 |
| strategy_no | 策略编号 | X | 60001 |
| strategy_code | 策略编码 | | 60134 |
| strategy_type | 策略类型 | X | 60165 |
| trade_market | 市场标识 | X | 60005 |
| trade_code | 证券代码 | X | 60006 |
| INTEGER_ORGS | 内部机构 | X | 8911 |
| QUERY_FLAG | 查询方向 | | 60106 |
| QUERY_POS | 定位串 | X | 60107 |
| QUERY_NUM | 查询行数 | | 60108 |

---

## 12001005 成交查询 (13 fields, 10 required)

| field_en | field_cn | req | FIX |
|----------|-----------|-----|-----|
| cust_id | 客户号 | X | 60004 |
| strategy_cod | 策略编码 | X | 60134 |
| cash_acct | 资金账户 | X | 10025 |
| cash_acct_type | 资金账号类型 | X | 60173 |
| trade_market | 市场标识 | X | 60005 |
| trade_code | 证券代码 | X | 60006 |
| strategy_no | 策略编号 | X | 60001 |
| stra_order_sn | 客户订单号 | X | 60025 |
| order_id | 订单号 | X | 37 |
| query_account | 查询账号标识 | | 60105 |
| query_flag | 查询方向 | | 60106 |
| query_pos | 定位串 | X | 60107 |
| query_num | 查询行数 | | 60108 |

---

## 12002001 历史策略查询 (15 fields, 10 required)

| field_en | field_cn | req | FIX |
|----------|-----------|-----|-----|
| bgn_date | 开始日期 | | 60148 |
| end_date | 结束日期 | | 60010 |
| cust_id | 客户号 | X | 60004 |
| strategy_code | 策略编码 | X | 60134 |
| cash_acct | 资金账户 | X | 10025 |
| cash_acct_type | 资金账号类型 | X | 60173 |
| trade_market | 市场标识 | X | 60005 |
| trade_code | 证券代码 | X | 60006 |
| strategy_no | 策略编号 | X | 60001 |
| strategy_bsn | 策略批号 | X | 60170 |
| strategy_type | 策略类型 | X | 60165 |
| query_account | 查询账号标识 | | 60105 |
| query_flag | 查询方向 | | 60106 |
| query_pos | 定位串 | X | 60107 |
| query_num | 查询行数 | | 60108 |

---

## 12005001 资金账户开户 (6 fields, 3 required)

| field_en | field_cn | req | FIX |
|----------|-----------|-----|-----|
| cust_id | 客户号 | | 60004 |
| cust_name | 客户名称 | X | 60262 |
| cash_acct | 资金账户 | | 10025 |
| cash_acct_type | 资金账号类型 | | 60173 |
| sub_sys_sn | 子系统编号 | X | 60007 |
| node_id | 节点编号 | X | 60012 |

---

## 12008004 策略平台撤单应答 (14 fields, 7 required)

| field_en | field_cn | req | FIX |
|----------|-----------|-----|-----|
| strategy_no | 策略编号 | | 60001 |
| raw_order_sn | 原客户订单号 | | 60033 |
| stra_order_sn | 客户订单号 | | 60025 |
| order_id | 柜台订单号 | X | 37 |
| cust_id | 客户号 | | 60004 |
| security_acct | 证券账户 | X | 60236 |
| occur_date | 发生日期 | X | 10059 |
| occur_time | 发生时间 | X | 10060 |
| trade_date | 交易日期 | X | 75 |
| order_status | 订单状态 | | 60027 |
| ret_code | 返回代码 | | 10008 |
| ret_info | 返回信息 | X | 60032 |
| run_mode | 运行模式 | | 60103 |
| cl_ord_id | T0算法申报号 | X | 60219 |

---

## 12008005 策略平台改单请求 (21 fields, 15 required)

| field_en | field_cn | req | FIX |
|----------|-----------|-----|-----|
| cust_id | 客户号 | | 60004 |
| cash_acct | 资金账户 | | 10025 |
| cash_acct_type | 资金账号类型 | | 60173 |
| security_acct | 证券账户 | X | 60236 |
| raw_order_sn | 原客户订单号 | | 60033 |
| oldest_stra_order_sn | 初始客户订单号 | | 60117 |
| stra_order_sn | 客户订单号 | X | 60025 |
| order_id | 柜台订单号 | X | 37 |
| order_qty | 订单数量 | X | 60149 |
| order_price | 委托价格 | X | 60026 |
| trade_market | 市场标识 | X | 60005 |
| time_in_force | 有效时间 | X | 59 |
| source_id | 渠道标识 | X | 10112 |
| trade_code | 证券代码 | X | 60006 |
| client_remark | 站点地址 | X | 60031 |
| side | 买卖方向 | X | 54 |
| channel | 委托方式 | X | 60003 |
| ord_type | 订单类型 | X | 40 |
| order_prop | 订单属性 | X | 60206 |
| expiration_time | 过期时间(内部链路) | X | 60111 |
| run_mode | 运行模式 | | 60103 |

---

## 12008006 策略平台改单应答 (13 fields, 6 required)

| field_en | field_cn | req | FIX |
|----------|-----------|-----|-----|
| strategy_no | 策略编号 | | 60001 |
| raw_order_sn | 原客户订单号 | | 60033 |
| stra_order_sn | 客户订单号 | | 60025 |
| order_id | 柜台订单号 | X | 37 |
| cust_id | 客户号 | | 60004 |
| security_acct | 证券账户 | X | 60236 |
| occur_date | 发生日期 | X | 10059 |
| occur_time | 发生时间 | X | 10060 |
| trade_date | 交易日期 | X | 75 |
| order_status | 订单状态 | | 60027 |
| ret_code | 返回代码 | | 10008 |
| ret_info | 返回信息 | X | 60032 |
| run_mode | 运行模式 | | 60103 |

---

## 12008999 策略平台成交推送 (33 fields, 22 required)

| field_en | field_cn | req | FIX |
|----------|-----------|-----|-----|
| strategy_no | 策略编号 | | 60001 |
| ord_action_type | 委托属性 | | 60168 |
| stra_order_sn | 客户订单号 | | 60025 |
| lastest_stra_order_sn | 最新客户订单号 | | 60116 |
| oldest_stra_order_sn | 初始客户订单号 | | 60117 |
| order_update_flag | 订单标志 | | 60118 |
| order_status | 订单状态 | | 60027 |
| cancel_qty | 撤单数量 | X | 60153 |
| order_qty | 订单数量 | X | 60149 |
| order_price | 委托价格 | X | 60026 |
| order_id | 柜台订单号 | X | 37 |
| cust_id | 客户号 | | 60004 |
| cash_acct | 资金账户 | X | 10025 |
| matched_date | 成交日期 | X | 60040 |
| matched_time | 成交时间 | X | 60041 |
| trade_date | 交易日期 | X | 75 |
| trade_market | 市场标识 | X | 60005 |
| trade_code | 证券代码 | | 60006 |
| currency | 币种 | X | 15 |
| side | 买卖方向 | X | 54 |
| matched_qty | 本次成交数量 | X | 60037 |
| matched_price | 本次成交价格 | X | 60038 |
| matched_type | 成交类型 | X | 60034 |
| exec_ref_id | 关联的成交编号 | X | 19 |
| matched_sn | 成交编号 | X | 60035 |
| report_no | 申报号 | X | 10009 |
| matched_tol_qty | 累计成交数量 | X | 60028 |
| matched_tol_amt | 累计成交金额 | X | 60029 |
| source_id | 渠道标识 | X | 10112 |
| ret_code | 返回代码 | | 10008 |
| ret_info | 返回信息 | X | 60032 |
| run_mode | 运行模式 | | 60103 |
| cl_ord_id | T0算法申报号 | X | 60219 |

---

## 12008998 更新strategy_entity表 (27 fields, 22 required)

| field_en | field_cn | req | FIX |
|----------|-----------|-----|-----|
| entity_code | 实体编码 | X | 20055 |
| broker_id | 经纪商编号 | X | 10022 |
| source_id | 渠道标识 | X | 10112 |
| cust_id | 客户号 | | 60004 |
| strategy_no | 策略编号 | | 60001 |
| cash_acct | 资金账户 | | 10025 |
| cash_acct_type | 资金账号类型 | | 60173 |
| channel | 委托方式 | X | 60003 |
| strategy_type | 策略类型 | X | 60165 |
| strategy_code | 策略编码 | X | 60134 |
| strategy_operate_type | 操作类型 | | 60042 |
| strategy_operate_result | 操作结果 | X | 60172 |
| strategy_exec_status | 策略执行状态 | X | 60171 |
| strategy_status | 策略状态 | X | 60164 |
| strategy_param | 策略参数 | X | 60163 |
| beg_time | 起始时间 | X | 60009 |
| end_time | 结束时间 | X | 60147 |
| start_date | 开始日期 | X | 60148 |
| over_date | 结束日期 | X | 60010 |
| strategy_opt_flow_sn | 策略操作流水号 | X | 60190 |
| exe_info | 执行依据 | X | 60141 |
| cli_reference_1 | 预留信息1 | X | 60193 |
| cli_reference_2 | 预留信息2 | X | 60194 |
| cli_reference_3 | 预留信息3 | X | 60192 |
| cli_reference_4 | 预留信息4 | X | 60197 |
| cli_reference_5 | 预留信息5 | X | 60198 |
| client_remark | 留痕信息 | X | 60031 |

---

## 12008997 更新策略内部状态表 (12 fields, 8 required)

| field_en | field_cn | req | FIX |
|----------|-----------|-----|-----|
| entity_code | 实体编码 | X | 20055 |
| broker_id | 经纪商编号 | X | 10022 |
| source_id | 渠道标识 | X | 10112 |
| cust_id | 客户号 | | 60004 |
| strategy_no | 策略编号 | | 60001 |
| cash_acct | 资金账户 | | 10025 |
| cash_acct_type | 资金账号类型 | | 60173 |
| strategy_type | 策略类型 | X | 60165 |
| strategy_code | 策略编码 | X | 60134 |
| inner_status_base | 策略内部基础状态 | X | 60167 |
| inner_status_price | 策略内部价格状态 | X | 60143 |
| inner_status_qty | 策略内部数量状态 | X | 60144 |

---

## 12008995 篮子接口ACK (24 fields, 9 required)

| field_en | field_cn | req | FIX |
|----------|-----------|-----|-----|
| entity_code | 实体编码 | X | 20055 |
| broker_id | 经纪商编号 | X | 10022 |
| source_id | 渠道标识 | X | 10112 |
| cust_id | 客户号 | | 60004 |
| strategy_code | 策略编码 | | 60134 |
| operate_type | 操作类型 | | 60042 |
| basket_opt_flow_sn | 篮子操作流水序号 | | 60241 |
| basket_ret_code | 篮子返回结果代码 | | 60239 |
| basket_free_text | 篮子返回信息说明 | | 60240 |
| instruction_id | 篮子ID | | 10196 |
| cash_acct | 资金账户 | | 10025 |
| cash_acct_type | 资金账号类型 | | 60173 |
| strategy_no | 策略编号 | | 60001 |
| strategy_opt_flow_sn | 策略操作流水号 | | 60190 |
| strategy_status | 策略状态 | | 60164 |
| strategy_exec_status | 策略执行状态 | X | 60171 |
| trade_unit_id | 指令交易单元 | | 10202 |
| cli_reference_1 | 预留信息1 | X | 60193 |
| cli_reference_2 | 预留信息2 | X | 60194 |
| cli_reference_3 | 预留信息3 | X | 60192 |
| cli_reference_4 | 预留信息4 | X | 60197 |
| cli_reference_5 | 预留信息5 | X | 60198 |
| ret_code | 返回结果代码 | | 10008 |
| free_text | 说明 | | 58 |

---

## 12008994 T0交易母单状态推送 (10 fields, 4 required)

| field_en | field_cn | req | FIX |
|----------|-----------|-----|-----|
| cust_id | 客户号 | | 60004 |
| strategy_no | 策略编号 | | 60001 |
| strategy_opt_flow_sn | 策略操作流水号 | X | 60190 |
| cash_acct | 资金账户 | | 10025 |
| cash_acct_type | 资金账号类型 | | 60173 |
| strategy_code | 策略编码 | | 60134 |
| strategy_status | 策略状态 | | 60164 |
| strategy_exec_status | 策略执行状态 | X | 60171 |
| ret_code | 返回结果代码 | X | 10008 |
| exe_info | 执行依据 | X | 60141 |

---

## 12008991 更新外部订单编号 (4 fields, 0 required)

| field_en | field_cn | req | FIX |
|----------|-----------|-----|-----|
| cust_id | 客户号 | | 60004 |
| stra_order_sn | 客户订单号 | | 60025 |
| trade_date | 交易日期 | | 75 |
| ext_ord_id | 外部订单编号 | | 60205 |

---

## 12008990 策略平台补委托 (35 fields, 14 required)

| field_en | field_cn | req | FIX |
|----------|-----------|-----|-----|
| stra_order_sn | 客户订单号 | | 60025 |
| trade_date | 交易日期 | | 75 |
| strategy_no | 策略编号 | | 60001 |
| cust_id | 客户号 | | 60004 |
| cash_acct | 资金账户 | | 10025 |
| cash_acct_type | 资金账号类型 | | 60173 |
| security_acct | 证券账户 | X | 60236 |
| trade_market | 市场标识 | | 60005 |
| trade_code | 证券代码 | | 60006 |
| ord_type | 订单类型 | | 40 |
| side | 买卖方向 | | 54 |
| order_qty | 订单数量 | | 60149 |
| order_price | 委托价格 | | 60026 |
| trig_price | 触发价格 | X | 60154 |
| time_in_force | 有效时间 | | 59 |
| order_status | 订单状态 | | 60027 |
| order_id | 柜台订单号 | | 37 |
| matched_tol_qty | 累计成交数量 | X | 60028 |
| matched_avg_price | 平均成交价格 | X | 60030 |
| cancel_qty | 已撤单数量 | X | 60153 |
| leaves_qty | 在途数量 | X | 60156 |
| ret_info | 返回信息 | X | 60032 |
| cl_ord_id | T0算法申报号 | X | 60219 |
| strategy_code | 策略编码 | | 60134 |
| cl_strategy_no | 客户端策略编号 | | 60000 |
| instruction_id | 指令ID | X | 10196 |
| source_id | 渠道标识 | X | 10112 |
| client_remark | 留痕信息 | X | 60031 |
| channel | 委托方式 | | 60003 |
| strategy_type | 策略类型 | | 60165 |
| trade_unit_id | 指令交易单元 | X | 10202 |
| position_effect | 开平仓 | X | 77 |
| order_prop | 订单属性 | | 60206 |
| ret_code | 返回代码 | | 10008 |
| order_flag | 订单标记 | | 60220 |

---

## 12008989 更新订单查询索引表 (4 fields, 0 required)

| field_en | field_cn | req | FIX |
|----------|-----------|-----|-----|
| cust_id | 客户号 | | 60004 |
| cash_acct | 资金账户 | | 10025 |
| query_index | 起始查询索引号 | | 60243 |
| position_str | 定位字符串 | | 20348 |

---

## 12009000 柜台下单委托请求 (26 fields, 26 required — ALL required)

| field_en | field_cn | req | FIX |
|----------|-----------|-----|-----|
| stra_order_sn | 客户订单号 | X | 60025 |
| trade_market | 市场标识 | X | 60005 |
| cust_id | 客户号 | X | 60004 |
| security_acct | 证券账户 | X | 60236 |
| trade_code | 证券代码 | X | 60006 |
| order_qty | 订单数量 | X | 60149 |
| order_price | 委托价格 | X | 60026 |
| ord_type | 订单类型 | X | 40 |
| expire_date | 到期日 | X | 432 |
| order_prop | 订单属性 | X | 60206 |
| side | 买卖方向 | X | 54 |
| source_id | 渠道标识 | X | 10112 |
| time_in_force | 有效时间 | X | 59 |
| client_remark | 站点地址 | X | 60031 |
| position_effect | 开平仓 | X | 77 |
| force_only_rth | 盘前后标识 | X | 10121 |
| channel | 委托方式 | X | 60003 |
| expire_time | 订单过期时间 | X | 126 |
| reference | 预留信息 | X | 60142 |
| Bcan_north_id | 客户北向BCAN码 | X | 10217 |
| expiration_time | 过期时间(内部链路) | X | 60111 |
| trade_board | 交易板块 | X | 60180 |
| cash_acct | 资金账户 | X | 10025 |
| cash_acct_type | 资金账号类型 | X | 60173 |
| ext_ord_id | 外部订单编号 | X | 60205 |
| trd_biz_type | 交易业务类型 | X | 60246 |

---

## 12009001 柜台撤单请求 (16 fields, 16 required — ALL required)

| field_en | field_cn | req | FIX |
|----------|-----------|-----|-----|
| raw_order_sn | 原客户订单号 | X | 60033 |
| stra_order_sn | 客户订单号 | X | 60025 |
| order_id | 订单号 | X | 37 |
| trade_market | 市场标识 | X | 60005 |
| cust_id | 客户号 | X | 60004 |
| trade_board | 交易板块 | X | 60180 |
| security_acct | 证券账户 | X | 60236 |
| cash_acct | 资金账户 | X | 10025 |
| cash_acct_type | 资金账号类型 | X | 60173 |
| order_qty | 订单数量 | X | 60149 |
| order_price | 委托价格 | X | 60026 |
| time_in_force | 有效时间 | X | 59 |
| source_id | 渠道标识 | X | 10112 |
| trade_code | 证券代码 | X | 60006 |
| client_remark | 站点地址 | X | 60031 |
| expiration_time | 过期时间(内部链路) | X | 60111 |

---

## 12009002 柜台改单请求 (17 fields, 17 required — ALL required)

| field_en | field_cn | req | FIX |
|----------|-----------|-----|-----|
| raw_order_sn | 原客户订单号 | X | 60033 |
| stra_order_sn | 客户订单号 | X | 60025 |
| order_id | 订单号 | X | 37 |
| trade_market | 市场标识 | X | 60005 |
| cust_id | 客户号 | X | 60004 |
| security_acct | 证券账户 | X | 60236 |
| order_qty | 订单数量 | X | 60149 |
| order_price | 委托价格 | X | 60026 |
| time_in_force | 有效时间 | X | 59 |
| source_id | 渠道标识 | X | 10112 |
| trade_code | 证券代码 | X | 60006 |
| client_remark | 站点地址 | X | 60031 |
| side | 买卖方向 | X | 54 |
| channel | 委托方式 | X | 60003 |
| ord_type | 订单类型 | X | 40 |
| order_prop | 订单属性 | X | 60206 |
| expiration_time | 过期时间(内部链路) | X | 60111 |

---

## 12009007 查询柜台委托信息 (11 fields, 10 required)

| field_en | field_cn | req | FIX |
|----------|-----------|-----|-----|
| cust_id | 客户号 | | 60004 |
| security_acct | 证券账户 | X | 60236 |
| cash_acct | 资金账户 | X | 10025 |
| cash_acct_type | 资金账号类型 | X | 60173 |
| order_id | 订单号 | X | 37 |
| stra_order_sn | 客户订单号 | X | 60025 |
| ext_ord_id | 外部订单编号 | X | 60205 |
| trade_market | 市场标识 | X | 60005 |
| client_remark | 站点地址 | X | 60031 |
| page_size | 分页大小 | X | 20396 |
| page_no | 分页页号 | X | 20395 |

---

## 12009008 查询柜台委托流水 (11 fields, 10 required)

| field_en | field_cn | req | FIX |
|----------|-----------|-----|-----|
| cust_id | 客户号 | | 60004 |
| security_acct | 证券账户 | X | 60236 |
| cash_acct | 资金账户 | X | 10025 |
| cash_acct_type | 资金账号类型 | X | 60173 |
| order_id | 订单号 | X | 37 |
| stra_order_sn | 客户订单号 | X | 60025 |
| ext_ord_id | 外部订单编号 | X | 60205 |
| trade_market | 市场标识 | X | 60005 |
| client_remark | 站点地址 | X | 60031 |
| page_size | 分页大小 | X | 20396 |
| page_no | 分页页号 | X | 20395 |

---

## 12009009 查询柜台成交流水 (8 fields, 6 required)

| field_en | field_cn | req | FIX |
|----------|-----------|-----|-----|
| cust_id | 客户号 | | 60004 |
| security_acct | 证券账户 | X | 60236 |
| cash_acct | 资金账户 | X | 10025 |
| cash_acct_type | 资金账号类型 | X | 60173 |
| order_id | 订单号 | | 37 |
| client_remark | 站点地址 | X | 60031 |
| page_size | 分页大小 | X | 20396 |
| page_no | 分页页号 | X | 20395 |

---

## 12009010 查询柜台委托(捡委托) (8 fields, 7 required)

| field_en | field_cn | req | FIX |
|----------|-----------|-----|-----|
| cust_id | 客户号 | | 60004 |
| cash_acct | 资金账户 | X | 10025 |
| security_acct | 证券账户 | X | 60236 |
| order_id | 订单号 | X | 37 |
| stra_order_sn | 客户订单号 | X | 60025 |
| trade_market | 市场标识 | X | 60005 |
| return_num | 查询返回数量 | X | 20396 |
| query_index | 起始查询索引号 | X | 20395 |

---

## 12009999 柜台成交推送 (26 fields, 26 required — ALL required)

| field_en | field_cn | req | FIX |
|----------|-----------|-----|-----|
| stra_order_sn | 客户订单号 | X | 60025 |
| ord_action_type | 委托属性 | X | 60168 |
| order_id | 柜台订单号 | X | 37 |
| cust_id | 客户号 | X | 60004 |
| cash_acct | 资金账户 | X | 10025 |
| occur_date | 发生日期 | X | 10059 |
| occur_time | 发生时间 | X | 10060 |
| trade_date | 交易日期 | X | 75 |
| trade_market | 市场标识 | X | 60005 |
| trade_code | 证券代码 | X | 60006 |
| currency | 币种 | X | 15 |
| order_qty | 订单数量 | X | 60149 |
| order_price | 委托价格 | X | 60026 |
| order_status | 订单状态 | X | 60027 |
| side | 买卖方向 | X | 54 |
| matched_qty | 本次成交数量 | X | 60037 |
| matched_price | 本次成交价格 | X | 60038 |
| matched_type | 成交类型 | X | 60034 |
| exec_ref_id | 关联的成交编号 | X | 19 |
| matched_sn | 成交编号 | X | 60035 |
| report_no | 申报号 | X | 10009 |
| matched_tol_qty | 累计成交数量 | X | 60028 |
| matched_tol_amt | 累计成交金额 | X | 60029 |
| source_id | 渠道标识 | X | 10112 |
| ret_code | 返回结果代码 | X | 10008 |
| free_text | 说明 | X | 60032 |

---

## 12009103 证券交易大约可买获取 (13 fields, 13 required — ALL required)

| field_en | field_cn | req | FIX |
|----------|-----------|-----|-----|
| client_remark | 站点地址 | X | 60031 |
| cash_acct_type | 资金账号类型 | X | 60173 |
| cust_id | 客户号 | X | 60004 |
| cash_acct | 资金账户 | X | 10025 |
| trade_board | 交易板块 | X | 60180 |
| security_acct | 证券账户 | X | 60236 |
| trade_code | 证券代码 | X | 60006 |
| order_price | 委托价格 | X | 60026 |
| time_in_force | 有效时间 | X | 59 |
| ord_type | 订单类型 | X | 40 |
| order_prop | 订单属性 | X | 60206 |
| side | 买卖方向 | X | 54 |
| internal_account | 股东代码 | X | 60208 |

---

## 12009100 T0柜台下单委托请求 (26 fields, 26 required — ALL required)

| field_en | field_cn | req | FIX |
|----------|-----------|-----|-----|
| stra_order_sn | 客户订单号 | X | 60025 |
| trade_market | 市场标识 | X | 60005 |
| cust_id | 客户号 | X | 60004 |
| security_acct | 证券账户 | X | 60236 |
| trade_code | 证券代码 | X | 60006 |
| order_qty | 订单数量 | X | 60149 |
| order_price | 委托价格 | X | 60026 |
| ord_type | 订单类型 | X | 40 |
| expire_date | 到期日 | X | 432 |
| order_prop | 订单属性 | X | 60206 |
| side | 买卖方向 | X | 54 |
| source_id | 渠道标识 | X | 10112 |
| time_in_force | 有效时间 | X | 59 |
| client_remark | 站点地址 | X | 60031 |
| position_effect | 开平仓 | X | 77 |
| force_only_rth | 盘前后标识 | X | 10121 |
| channel | 委托方式 | X | 60003 |
| expire_time | 订单过期时间 | X | 126 |
| reference | 预留信息 | X | 60142 |
| Bcan_north_id | 客户北向BCAN码 | X | 10217 |
| expiration_time | 过期时间(内部链路) | X | 60111 |
| trade_board | 交易板块 | X | 60180 |
| cash_acct | 资金账户 | X | 10025 |
| cash_acct_type | 资金账号类型 | X | 60173 |
| ext_ord_id | 外部订单编号 | X | 60205 |
| commission | 费率代码 | X | 61089 |

---

## 12000997 手工发布事件 (2 fields, 2 required — ALL required)

| field_en | field_cn | req | FIX |
|----------|-----------|-----|-----|
| EVENT_ID | 事件号 | X | 10000 |
| EVENT_CONTENT | 事件内容 | X | 10001 |

---

## 12000999 行情回放 (23 fields, 21 required)

| field_en | field_cn | req | FIX |
|----------|-----------|-----|-----|
| MKT_DATE | 行情日期 | X | 10000 |
| MKT_TIME | 行情时间 | X | 10001 |
| TRD_CODE | 品种 | | 10002 |
| STKEX | 交易所 | | 10003 |
| CUR_PRICE | 当前价 | X | 10004 |
| PREV_CLOSE_PRICE | 昨收价 | X | 10005 |
| TOP_PRICE | 涨停价 | X | 10006 |
| BOTTOM_PRICE | 跌停价 | X | 10007 |
| OPEN_PRICE | 开盘价 | X | 10008 |
| HIGH_PRICE | 最高价 | X | 10009 |
| LOW_PRICE | 最低价 | X | 10010 |
| MATCH_VOL | 总成交量 | X | 10011 |
| MATCH_AMT | 总成交额 | X | 10012 |
| ANS_QUOTE | 卖方盘口 | X | 10014 |
| BID_QUOTE | 买方盘口 | X | 10013 |
| MKT_STATUS | 行情状态 | X | 10015 |
| MKT_TYPE | 行情类型 | X | 10016 |
| K_LINE_TIMES | K线时间戳 | X | 10017 |
| FORMULAR_DATA | 指标行情数据 | X | 10018 |
| CQ_DATE | 除权日期 | X | 10019 |
| DO_NOT_SAVE_MKT | 不缓存行情 | X | 10020 |
| YIELD | 到期收益率 | X | 10030 |
| QUEUE_JSON | 发送json到指定队列 | X | 99999 |
