# DB Assertions for Forwarding Test Cases (2026-06-05)

## When to use

When forwarding (转发) interfaces have associated database tables (关联表) documented in the interface spec Excel, add MySQL assertions to the RF test cases that exercise the write/read paths.

## Architecture

### mysql_helper.py — Python MySQL helper library

Place in `robot_tests_win/mysql_helper.py`. Provides `MySQLHelper` class with `ROBOT_LIBRARY_SCOPE = 'SUITE'`.

```python
import pymysql
import pymysql.cursors

class MySQLHelper:
    ROBOT_LIBRARY_SCOPE = 'SUITE'
    
    def __init__(self):
        self._conn = None
        self._host = '10.210.2.41'     # default, can override
        self._port = 3306
        self._user = 'sa'
        self._password = 'Kingdom898'
        self._database = 'ksmp_ses'
    
    def db_connect(self, host=None, port=None, user=None, password=None, database=None):
        """Connect with optional overrides."""
        self._conn = pymysql.connect(
            host=host or self._host,
            port=int(port) if port else self._port,
            user=user or self._user,
            password=password or self._password,
            database=database or self._database,
            charset='utf8mb4',
            cursorclass=pymysql.cursors.DictCursor  # returns dict, not tuple
        )
    
    def db_query_one(self, sql):
        """Return first row as dict, or None."""
        with self._conn.cursor() as cursor:
            cursor.execute(sql)
            return cursor.fetchone()
    
    def db_query_all(self, sql):
        """Return all rows as list of dicts."""
        with self._conn.cursor() as cursor:
            cursor.execute(sql)
            return cursor.fetchall()
    
    def db_disconnect(self):
        if self._conn:
            self._conn.close()
            self._conn = None
```

### RF usage

In the forwarding test file's `*** Settings ***`:

```robot
Library           mysql_helper.MySQLHelper    WITH NAME    DB
Suite Setup       DB.db_connect
Suite Teardown    DB.db_disconnect
```

The `Suite Setup` / `Suite Teardown` pattern ensures one connection per suite (file), opened before tests and closed after. This avoids per-test connect/disconnect overhead.

## Write-path assertion pattern (insert/update)

For interfaces that WRITE data (e.g., 普通单委托 → strategy_order):

```robot
10388101_12000030_业务_正常下单
    ... (API call, msgcode validation) ...
    ${order_sn}=    Get From Dictionary    ${first}    9107    # stra_order_sn from response
    Log    下单成功，客户订单号: ${order_sn}
    # === DB断言 ===
    ${row}=    DB.db_query_one    SELECT stra_order_sn, cust_id, cash_acct, security_acct, trade_code, order_qty, order_price, trade_market, trade_board FROM strategy_order WHERE stra_order_sn=${order_sn}
    Should Not Be Equal    ${row}    ${NONE}    strategy_order未找到记录
    # Verify key fields match API input params
    Should Be Equal As Strings    ${row['cash_acct']}    1010010088
    Should Be Equal As Strings    ${row['security_acct']}    A100022290
    Should Be Equal As Strings    ${row['trade_code']}    600000
    ${qty_int}=    Convert To Integer    ${row['order_qty']}
    Should Be Equal As Integers    ${qty_int}    1000
```

**Key points:**
- Use `DB.db_query_one` (singular) for uniqueness checks — verifies exactly one record
- Compare `Should Not Be Equal    ${row}    ${NONE}` first (existence check) — gives clear error message vs generic "Dictionary does not contain key"
- Convert numeric DB columns (`bigint` → `Convert To Integer`) before comparing — RF `Should Be Equal As Integers` vs `Should Be Equal As Strings` must match the type
- Only assert fields that have known deterministic values from the test's input params (not auto-generated fields like `create_time`)

## Read-path assertion pattern (query)

For interfaces that READ data (e.g., 委托查询 → strategy_order):

```robot
... (API call to query, get body list) ...
    # === DB断言: API返回与DB一致 ===
    ${db_rows}=    DB.db_query_all    SELECT * FROM strategy_order WHERE strategy_no=${strategy_no} ORDER BY stra_order_sn
    ${db_count}=    Get Length    ${db_rows}
    ${api_count}=    Get Length    ${body}
    Should Be Equal As Integers    ${api_count}    ${db_count}    API返回条数与DB不一致
    # Verify first record fields match
    ${first_db}=    Get From List    ${db_rows}    0
    ${first_api}=    Get From List    ${body}    0
    Should Be Equal As Strings    ${first_api['60006']}    ${first_db['trade_code']}
    Should Be Equal As Strings    ${first_api['60180']}    ${first_db['trade_board']}
```

**Key points:**
- Query DB with same filters as API call
- Compare record COUNT first (quick structural check)
- Map API response FIX IDs → DB column names for field-level comparison

## Table-to-column mapping reference

### strategy_order (from ksmp_ses_mysql.sql)
| DB column | Type | Description | Input FIX ID | API return FIX ID |
|-----------|------|-------------|-------------|-------------------|
| stra_order_sn | bigint | 客户订单号 | — | 9107 |
| cust_id | varchar(64) | 客户号 | 8902 | — |
| cash_acct | varchar(20) | 资金账户 | 8920 | 8920 |
| cash_acct_type | char(1) | 资金账号类型 | 8826 | 8826 |
| security_acct | varchar(20) | 证券账户 | 448 | — |
| strategy_no | bigint | 策略编号 | 9106 | 9106 |
| strategy_code | int | 策略编码 | 9101 | 9101 |
| trade_market | char(1) | 市场标识 | 207 | — |
| trade_board | varchar(4) | 交易板块 | 625 | — |
| trade_code | varchar(64) | 证券代码 | 48 | 48 |
| order_qty | bigint | 委托数量 | 38 | 38 |
| order_price | bigint | 委托价格(×10000) | 44 | 44 |
| order_status | char(1) | 委托状态 | — | — |
| side | char(1) | 买卖方向 | — | — |
| trade_biz | smallint | 交易业务 | 8842 | 8842 |
| trade_biz_action | smallint | 业务活动 | 40 | 40 |

**Price scaling**: `order_price` is stored as `bigint` (price × 10000). If the test input is `9.35`, the DB value is `93500`. When asserting, convert: `${price_int}=    Evaluate    int(float(9.35) * 10000)` → `93500`.

### strategy_execution (from ksmp_ses_mysql.sql)
| DB column | Type | Description |
|-----------|------|-------------|
| stra_order_sn | bigint | 客户订单号 |
| matched_sn | varchar(64) | 成交编号 |
| matched_qty | bigint | 成交数量 |
| matched_price | bigint | 成交价格(×10000) |
| matched_amt | bigint | 成交金额 |
| matched_date | int | 成交日期 |
| trade_date | int | 交易日 |

### strategy_entity (from ksmp_ses_mysql.sql)
| DB column | Type | Description |
|-----------|------|-------------|
| strategy_no | bigint | 策略编号 |
| cl_strategy_no | varchar(32) | 客户端策略编号 |
| strategy_code | int | 策略编码 |
| strategy_status | char(1) | 策略状态 |
| cash_acct | varchar(20) | 资金账户 |
| cust_id | varchar(64) | 客户号 |
| instruction_id | varchar(64) | 指令编号 |

## SQL table structure discovery

Table definitions live in:
```
E:\金证上海总部\KSMP流水线\KSMP_SES_4.0.0.0(B)_STD_标准版_中金财富\maServer\s_smp\script\table\
```

Key files:
- `ksmp_ses_mysql.sql` — strategy_order, strategy_execution, strategy_order_flow, strategy_entity, strategy_state, etc.
- `ksmp_sm_mysql.sql` — strategy_manage, strategy_param_define, etc.

Table creation format (no backticks, lowercase names):
```sql
create table strategy_order
(
   id                   bigint not null AUTO_INCREMENT,
   stra_order_sn        bigint not null default 0,
   cash_acct            varchar(20) not null,
   ...
   UNIQUE (id),
   primary key (...)
);
```

Parse column definitions from these files to build the field mapping table.

## Files needing DB assertions (2026-06-05 status)

| Forwarding file | Excel 关联表 | Write/Read | Status |
|----------------|-------------|-----------|--------|
| 转发_普通单委托 | strategy_order, strategy_order_flow, strategy_execution | Write | ✅ Done |
| 转发_普通单撤单 | strategy_order | Read | ⏳ Pending |
| 转发_条件单委托 | strategy_entity | Write | ⏳ Pending |
| 转发_启停接口 | strategy_entity | Read | ⏳ Pending |
| 转发_委托查询(策略) | strategy_entity | Read | ⏳ Pending |
| 转发_委托查询 | strategy_order | Read | ⏳ Pending |
| 转发_子委托查询 | strategy_order | Read | ⏳ Pending |
| 转发_成交查询 | strategy_execution | Read | ⏳ Pending |
