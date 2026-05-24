# KSMP-SES Project Audit Findings (2026-05-23)

## Project
- Path: `D:/中金财富新策略执行平台/KSMP_SES_接口测试/robot_tests_win`
- 76 .robot files (87 original, 11 duplicate files removed)
- common.robot: 8122 lines / 358KB — 71 Get Interface keyword definitions + shared test keywords
- business_keywords.robot: 299 lines — 58 interface wrapper keywords

## Architecture

### Host Config (P0 — FIXED)
- `init.robot` `${HOST}` = `10.81.21.25` (was `10.210.6.221`)
- `common.robot` `${HOST}` = `10.81.21.25` (already correct)
- **Always use init.robot HOST, not common.robot's duplicate** — business_keywords imports init.robot

### Key File Paths
- Test files: `D:/中金财富新策略执行平台/KSMP_SES_接口测试/robot_tests_win/*.robot`
- common.robot keyword signature: `Get Interface {func_id}` → returns `${field_map} ${cn_map} ${type_map} ${in_list} ${req_list}`
- business_keywords: `业务接口调用 ${func_id} ${params_dict}` → calls `Ma Cli Call Test`

### common.robot Structure
- Lines 1-10: Settings (Collections + MaCliApiTest + Resources)
- Lines 11-7938: 71 `Get Interface N` keywords (field_map/en→fix_id, cn_map/en→cn_name, type_map/fix_id→col_type, in_list, req_list)
- Lines 7939-7955: `Get Placeholder By Type` — generates test placeholder values by column type
- Lines 7956-7968: `Get FIX ID From English Name` + `获取字段中文名`
- Lines 7970-8028: `Get All Base Params`, `Get Protocol Only Params`, `Call Api By Func Id`
- Lines 8030-8070: `Call Api By Func Id With Remove` + `Call Api By Func Id With Empty`
- Lines 8072-8077: `Create Server Dict`
- Lines 8079-8122: Test keywords — `全部字段缺失`, `必填字段缺失`, `非必填字段不传`, `非必填字段传空值`

### business_keywords Key Patterns
```robot
业务接口调用
    # Lines 10-19: Build fixpram with 8 protocol fields (8810-8920)
    # Line 20: Split params_dict → 8xxx keys → fixpram, rest → unfixpram
    # NOTE: Lines 11-19 are immediately overwritten by line 21 — dead code but harmless
    ${split}=    Evaluate    ({k: v for k, v in $params_dict.items() if str(k).startswith('8')}, ...)
    ${fixpram}=    Set Variable    ${split}[0]
    ${unfixpram}=    Set Variable    ${split}[1]
```

## P0 Issues — Remaining

### 1. 必填字段定义矛盾 (3 pairs still have conflicting req_list)

| func_id | retained file | issue |
|---------|-------------|-------|
| 12008994 | `12008994_T0交易，母单状态推送.robot` | req_list in common.robot vs test file may differ |
| 12008997 | `12008997_更新策略内部状态表，strategy_state.robot` | req_list conflict |
| 12008998 | `12008998_更新strategy_entity表，撤单，改单，启停.robot` | req_list conflict |

**Action required:** Verify against SES XML interface docs. Update common.robot `req_list` for these 3 interfaces.

## P1 Issues — Fixed

### HOST conflict
- `init.robot` was `10.210.6.221`, `common.robot` was `10.81.21.25` — **FIXED** (init.robot updated to `10.81.21.25`)

### business_keywords mixed indentation
- `接口_12008003_策略平台撤单请求` block used spaces instead of tabs on lines 102-105 — **FIXED** (all lines now use `\t`)

### Protocol field comments
- 8 protocol fields (8810, 8811, 8812, 8813, 8814, 8815, 8821, 8826, 8920) had no comments — **FIXED** (added `# 版本号`, `# 序列号`, `# 渠道`, `# 加密标识`, `# 发送序号`, `# 功能号`, `# 认证类型`, `# 备用`, `# 签名`)

## P2 Issues — Fixed

### Duplicate test files (11 pairs → deleted older version)
| Deleted file | Reason |
|-------------|--------|
| `12000997_手工发布事件.robot` | `12000997_手工发布事件测试用途.robot` more complete (13 TC vs 9 TC) |
| `12000019_策略人工干预.robot` | `12000019_策略人工干预接口.robot` same content + has Chinese field names |
| `12001003_子委托查询(指定订单号).robot` | `12001003_子委托查询.robot` same content + has Chinese field names |
| `12008994_T0交易母单状态推送.robot` | `12008994_T0交易，母单状态推送.robot` more complete (37 vs 33 TC) |
| `12008997_更新策略内部状态表.robot` | `12008997_更新策略内部状态表，strategy_state.robot` more complete (45 vs 37 TC) |
| `12008998_更新strategy_entity表.robot` | `12008998_更新strategy_entity表，撤单，改单，启停.robot` more complete (103 vs 69 TC) |
| `12009007_查询柜台委托信息.robot` | `12009007_查询柜台委托信息检漏.robot` more complete (47 vs 29 TC) |
| `12009008_查询柜台委托流水.robot` | `12009008_查询柜台委托流水检漏.robot` more complete (47 vs 29 TC) |
| `12009009_查询柜台成交流水.robot` | `12009009_查询柜台成交流水检漏.robot` more complete (33 vs 25 TC) |
| `12009010_查询柜台委托.robot` | `12009010_查询柜台委托捡委托.robot` more complete (35 vs 23 TC) |
| `12009103_证券交易大约可买获取.robot` | `12009103_证券交易_大约可买获取.robot` more complete (57 vs 31 TC) |

## Test Case Naming Convention
Format: `{func_id}_{fix_id}_{english_field_name}_{chinese_field_name}_{test_type}`
- test_type: `缺失_必填`, `不传_非必填`, `传空值_非必填`
- Example: `12000001_60000_cl_strategy_no_客户端策略编号_缺失_必填`
