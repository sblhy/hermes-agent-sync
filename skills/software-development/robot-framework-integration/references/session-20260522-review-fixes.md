# Session 2026-05-22: Test Case Review & Runtime Bug Fixes

## Context
User asked for comprehensive test case review (评审RF的测试用例) across 4 dimensions:
syntax/format, assertion correctness, test coverage, code quality.
Review found 7 issues; user requested fixes for issues 1-3, keep issue 4 as-is.

## Review Findings

### 1. 12000001_策略委托.robot: 4-space indent instead of Tab
72 lines with 4-space, 0 with Tab. All other 43 test files used Tab correctly.
**Fix**: Convert 4-space to Tab.

### 2. 43 test files had `common.全部字段缺失` prefix
Inconsistent with other keyword calls (必填字段缺失 etc without prefix).
This was a follow-up to Bug 28 — the original fix only removed `    common.` (4-space variant)
but missed `\tcommon.` (Tab variant).
**Fix**: `content.replace('\tcommon.全部字段缺失', '\t全部字段缺失')` → 43 replacements.

### 3. `非必填字段不传` / `非必填字段传空值`: missing assertions
Both keywords only logged msgcode/msgtext without validating.
**Fix**: Added `Should Not Be Equal As Integers    ${msg_code}    -243003` after Log.

### 4. 12009003-12009006: Get Params without test files (kept as-is per user)
4 extra Get Params N keywords with no corresponding test .robot files.

### 5. `${FIELD_NAMES}` dead code in Variables section
Defined but never referenced. Low priority, not fixed.

### 6. `获取字段中文名` keyword name misleading
Returns FIX IDs from field_map, not Chinese names. Low priority, not fixed.

## Runtime Bugs Discovered During Test Run

### Bug 45: Get All Base Params Double-Assignment Unpacks Dict
```
FAIL: Cannot set variables: Expected 2 return values, got 22.
```
`Get All Base Params` had `${field_map}    ${params}=    Run Keyword    Get Params ${func_id}    ${params}`
RF unpacks dict items into 2 variables — dict has 22+ entries → fails.
**Fix**: Single assignment `${field_map}=    Run Keyword    Get Params ${func_id}    ${params}`

### Bug 46: Missing `${params}= Create Dictionary` in Get Params N
```
TypeError: Expected argument 1 to be a dictionary or dictionary-like, got string instead.
```
`Get FIX ID From English Name` calls `Run Keyword Get Params ${func_id} ${params}` with `${params}=${EMPTY}`
(default). RF passes `${EMPTY}` as empty string. Inside `Get Params N`, `Set To Dictionary ${params} ...`
fails because ${params} is a string.
**Fix**: Added `${params}=    Create Dictionary` to all 44 Get Params N keywords after `[Arguments]`.

### Bug 47: `${field_map}=<TAB>Create Dictionary` — Tab After `=` Causes Parse Failure
`${field_map}=\tCreate Dictionary` uses TAB between `=` and `Create Dictionary`.
RF may misparse keyword call, leaving field_map empty despite Set To Dictionary calls.
**Fix**: Changed to `${field_map}=    Create Dictionary` (4 spaces after `=`) in 44 occurrences.

## Verification
- Dryrun after all fixes: **932 tests, 932 passed, 0 failed**
- 12000001 indent: Tab=72, 4sp=0
- `common.全部字段缺失` residual: 0
- `非必填字段不传` assertion: Should Not Be Equal As Integers -243003 ✅
- `非必填字段传空值` assertion: Should Not Be Equal As Integers -243003 ✅
- Double assignment residual: 0
- Tab-after-equals residual: 0
- params= Create Dictionary: 45 occurrences (1 in Get All Base Params + 44 in Get Params N)

## Remaining Issues (Not Fixed)
- Server IP `${HOST}` = 10.210.6.221 is outdated; correct IP: 10.81.21.25
- Tests hit CONNECT SERVER ERROR due to wrong IP
- Some tests: `Dictionary does not contain key 'channel'` / 'trade_market' / 'strategy_param' — field names in test cases that are not in Get Params 12000001 field_map
