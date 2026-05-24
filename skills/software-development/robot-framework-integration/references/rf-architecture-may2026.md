# RF Test Suite Architecture (2026-05 confirmed)

## File Layout
```
robot_tests_win/
  field_definitions.robot  (~7932 lines) — FIELD DATA AUTHORITY
  common.robot            (~212 lines)  — KEYWORD UTILITIES
  init.robot              (~session vars)
  business_keywords.robot  (~301 lines)  — BUSINESS COMPOSITE KEYWORDS
  *.robot (73 test files) — TEST CASES
```

## Two-Layer Model
- **`field_definitions.robot`**: Contains all 71 `Get Interface N` keywords. Each returns 5 values: `${field_map} ${cn_map} ${type_map} ${in_list} ${req_list}`. This is the field data authority (FIX ID, Chinese name, type, required list).
- **`common.robot`**: Infrastructure keywords (Get All Base Params, Call Api By Func Id, 必填字段缺失, 非必填字段不传, etc.). Imports `field_definitions.robot` via `Resource field_definitions.robot`. Also defines `${HOST}` = 10.81.21.25 (the authoritative value).
- **`init.robot`**: Session variables. HOST aligned to 10.81.21.25 (same as common.robot).
- **`business_keywords.robot`**: Business-level composite keywords built on top.

## Key Keyword Chain (必填/非必填字段测试)
```
测试用例 → 必填字段缺失/非必填字段不传/非必填字段传空值
  → Get FIX ID From English Name (field_map[${field_name}])
  → Get All Base Params (builds full params dict)
  → Call Api By Func Id With Remove/With Empty
  → Ma Cli Call Test → server
```

## FIX ID Mapping Architecture
- All 71 interfaces use the same `Get Interface N` pattern in `field_definitions.robot`
- `Get FIX ID From English Name` reads from `field_map` only — single FIX ID per field name
- `ext_ord_id` issue: SES XML defines IN=60205 / OUT=60031, but RF field_map uses single FIX ID. Not yet corrected.
