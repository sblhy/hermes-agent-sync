# MaCliApiTest Windows Robot Framework Migration — Real Example

## Context
- Source: Linux `robot_tests/` with `MaCliApiLibrary.py` adapter + YAML data files
- Target: Windows `robot_tests_win/` using `MaCliApiTest` pip package directly
- User confirmed **方案B** (direct use, no adapter layer)

## Two viable approaches

### 方案A — Adapter layer (MaCliApiLibrary.py shim)
Write a `MaCliApiLibrary.py` that wraps `MaCliApiTest` and exposes the Linux interface.
Trade-off: preserves consumer code, but adds maintenance burden of keeping the adapter in sync.
*User explicitly rejected this approach.*

### 方案B — Direct use (what was built)
Convert `.robot` files to call `MaCliApiTest` keywords directly. No adapter, no YAML files.
*User confirmed this approach.*

## What was built (方案B)

```
robot_tests_win/
├── init.robot               — ${HOST} + ${PORT} only (no USER/PWD needed)
├── common.robot             — 4 field-missing test keywords + 12 Get Base Params N
├── business_keywords.robot  — 12 interface keywords + field name→ID converter
└── 14 test .robot files     — 290 test cases total
```

### Call chain
```
test case
  └─ common.robot keyword (field missing checks)
       └─ Call Api By Func Id ${func_id} ${params}
            └─ 业务接口调用 ${func_id} ${params}
                 ├─ build fixpram: {"8810":"8888","8811":"1","8812":"PC","8813":"F",
                 │                  "8814":"0","8821":"101","8826":"0","8920":"", "8815":func_id}
                 ├─ Convert Field Names To Numeric Ids  → numeric ID dict
                 └─ Ma Cli Call Test ${server} ${func_id} ${fixpram} ${unfixpram} B B
                      → {'msgcode':..., 'body':..., 'msgtext':...}
                 └─ normalize → [ret_code, msg_code, msg_text]
```

### fixpram is always fixed
All 8810/8811/8812/8813/8814/8821/8826/8920 are constant. Only 8815 changes per call (set to func_id).
8815 is NOT a business field — it's injected in the keyword, not from params.

### Field name → numeric ID conversion
`business_keywords.robot` defines `${GLOBAL_FIELD_MAPS}` as 12 `&{N_FIELD_MAP}` dicts.
Each interface keyword calls `Convert Field Names To Numeric Ids` which looks up each
field name in the appropriate `&{N_FIELD_MAP}` and replaces keys with numeric ID strings.

### Return normalization
Windows `Ma Cli Call Test` returns `{'msgcode': N, 'body': ..., 'msgtext': '...'}`
Must convert to `[ret_code, msg_code, msg_text]` — `[0, msgcode, msgtext]` — because
common.robot keywords access it as `${ret}[0]`, `${ret}[1]`, `${ret}[2]`.

## Key pitfalls

### Robot Framework dict variable format
`&{VAR}` must have NO leading whitespace. `&{ 12000001_FIELD_MAP }` (space after `&{`)
causes "Invalid variable" errors at parse time. Fix: `&{12000001_FIELD_MAP}`.

### Run Keyword from variable holding keyword name
`Run Keyword` expects a string. If the variable holds the keyword name, pass it directly
(not quoted). Use `Get Interface Name` to build a mapping dict and lookup the keyword name.

### bool vs str from Robot Framework
RF passes Python `bool` objects, not strings. Guard with `isinstance(x, bool)` before
calling string methods on RF parameters.

## Key files
- `robot_tests_win/business_keywords.robot` — 12 interface keywords + GLOBAL_FIELD_MAPS
- `robot_tests_win/common.robot` — hardcoded Get Base Params N (no YAML), field missing checks
- `robot_tests_win/init.robot` — HOST + PORT only
