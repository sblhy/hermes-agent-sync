# robot_tests_win Review — 2026-06-01 Session Findings

Concrete findings from the first review pass on this directory. Use as a worked
example for the methodology described in `../SKILL.md` (Phase 1 structural scan).

## Corpus

- **Path**: `E:\金证上海总部\中金财富新策略执行平台\KSMP_SES_接口测试\robot_tests_win`
- **Files**: 107 .robot files (100 business + 7 `转发_*`)
- **Test cases**: 2541 (per `[Documentation]` count proxy)
- **Total size**: ~600KB

## High-risk findings (4 categories, with concrete file:line anchors)

### 1. field_definitions.robot duplicate `Set To Dictionary` rows (1549 redundant)

```python
# from session scan
re.findall(r'Set To Dictionary\s+\$\{field_map\}\s+(\S+)\s+(\d+)', content)
# → 1917 total, 185 duplicate (en, fix) pairs, 1549 redundant rows
```

Top offenders (from Counter):
- `'id' -> 60004`: x62
- `'acct' -> 10025`: x54
- `'type' -> 60173`: x49
- `'no' -> 60001`: x42
- `'sn' -> 60025`: x40
- `'code' -> 60006`: x35
- `'id' -> 37`: x35
- `'market' -> 60005`: x33
- `'code' -> 60134`: x32
- `'acct' -> 60236`: x32

Root cause: generator does Cartesian product of multi-alias English names
(`id`, `code`, `type` — short names) without dedup. RF doesn't error, but file
is bloated 80%.

### 2. Duplicate test files / case-name collisions

- `12008991_更新外部订单编号.robot` (9 cases) and `12008991_更新策略委托表"外部订单编号".robot` (5 cases) — same func_id, different test name sets. Test cases `12008991_ALL_必填字段缺失` and `12008991_60004_cust_id_…` appear in both.
- `12001003_委托查询.robot` (115 cases) and `12001003_子委托查询.robot` (17 cases) — same func_id, different content. Both have `12001003_ALL_必填字段缺失` and `12001003_75_trade_date_交易日期_缺失_必填`.

RIDE / robot will silently pick one (last-loaded). User sees one set "missing".

### 3. Sparse / empty files (≤ 1 test case)

```
12009003_资金查询请求.robot            1x
12009004_持仓查询请求.robot            1x
12009005_下单试算.robot                1x
12009006_改单试算.robot                1x
12009504_股份划拨.robot                1x
转发_普通单撤单-10388102_…robot        1x
```

All contain only the `ALL_必填字段缺失` test (no per-field cases, no business
test). Running them = one assertion that empty param triggers -243003.
Either complete or delete.

### 4. Single field mapped to multiple FIX IDs (side-effect of #1)

In `12009200_普通委托透传.robot`:
- `STK_BIZ` appears as FIX 60206 and 54, both labeled "证券业务"
- `STK_BIZ_ACTION` appears as FIX 40 and 59, both labeled "业务行为"

Both pairs are listed as 必填 in the same test file. The "删除必填字段后返回-243003"
test will be flaky depending on which one gets removed first; expected msgcode
will fire on the first one and the second one will either get masked or test
unintended overlap.

## Medium-risk findings

### 5. `12009200_普通委托透传.robot` uses `F60025` as field name

```
12009200_60025_F60025_客户订单号_不传_非必填
    非必填字段不传    12009200    F60025
```

`F` prefix on a FIX ID looks like a generator bug (FIX 60025 + literal `F`).
`Get FIX ID From English Name` will fall back to using `F60025` as the dict key;
the server will reject. The original (intended) field name is likely
`STRA_ORDER_SN` or `60025`.

### 6. Duplicate `Create Server Dict` keyword

Defined in both:
- `common.robot` (lines ~257-262)
- `business_keywords.robot` (lines ~18-24)

Only `common.robot` is `Resource`d by business files, so the duplicate is dead
code. But if any test ever does `Resource business_keywords.robot`, there will
be a conflict. Recommendation: remove the dead one from `business_keywords.robot`.

### 7. Forwarding test file redeclares `${DEFAULT_CUACCT_CODE}`

`转发_普通单委托-10388101_转发_12000030.robot` lines 13-15:
```robot
*** Variables ***
${DEFAULT_CUACCT_CODE}    1010010088
${DEFAULT_CUACCT_TYPE}    0
```

`common.robot` already declares both. RF will emit "Variable redefined" warning
on every run. Remove the duplicates from this forwarding file.

### 8. Each forwarding test file defines its own `Get xxx Success Params`

`转发_普通单委托-10388101_转发_12000030.robot` defines `Get 10388101 Success Params`
and `Get 10388101 Success Biz Params` inline. If more forwarding files follow
the same pattern, this is duplication. Extract to `common.robot` with
parametrized `{func_id}`.

### 9. `Log ret=${ret}` in test body

`转发_…robot` line: `Log    ret=${ret}` inside the `业务_正常下单` test case.
Per user preference: no debug logs in test bodies (FOR loops banned, but the
spirit applies). Borderline; consider replacing with `Log Many` only for
specific keys, or removing entirely.

### 10. Mixed-case field names in same file

`12001004_子委托查询.robot` uses both:
- Upper: `QUERY_FLAG` / `QUERY_NUM` / `INT_ORGS`
- Lower: `cash_acct` / `currency` / `order_id` / `time_in_force`

Both styles resolve via the dual-key `field_map`, but a single style per file
(ideally lower) is cleaner. Reflects generator reading both KCOS (upper) and
SES (lower) XML.

## Low-risk findings

### 11. `Verify Out Params Structure` defined but under-deployed

`common.robot` defines the keyword; the memory note claims it was "deployed to
all 61 business tests (2026-05-29)". Phase-1 scan finds only 1 actual call
site: `转发_普通单委托-10388101_转发_12000030.robot`. Either memory is stale or
deployment was reverted. Worth confirming with user.

### 12. Adapter forwarding 90001 vs native -243003

`转发_普通单委托-10388101_转发_12000030.robot` 3 cases expect `90001` for
removed business fields (48, 38, 9101). This is correct per
`xml-rf-test-generation` Pitfall #9 — flag for completeness but not a bug.

### 13. Output structure

Recommend running `robot --dryrun --output NONE --log NONE` to confirm 2541
cases all parse before any deep review. The duplicate file issue from #2
will surface as a "duplicate test name" warning at parse time.

## Recommended fix order (for user approval)

1. **field_definitions.robot dedup** (one-pass Python script, 1549 → ~368 rows)
2. **Re-generate** `12009200_普通委托透传.robot` (resolves #4, may resolve #5)
3. **Merge or rename** duplicate `12008991_*` and `12001003_*` files
4. **Fill or delete** the 6 sparse files (#3)
5. **Remove dead code**: `Create Server Dict` from `business_keywords.robot` (#6)
6. **Remove duplicate Variables** in `转发_普通单委托-…robot` (#7)
7. **Extract** `Get xxx Success Params` into `common.robot` (#8)
8. (Optional) Style pass: lowercase-only field names (#10)
9. (Optional) Phase 2: delegate to DeepSeek for the residual 95+ files

After fixes 1-7, run dryrun. If 2541 - {deleted} cases still pass, ready for
Phase 2 sweep or production run.
