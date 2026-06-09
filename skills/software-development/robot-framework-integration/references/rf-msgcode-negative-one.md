# RF msgcode=-1 Server No-Response Pattern

## Problem

When MaCliApiTest API returns `{'msgcode': -1, 'msgtext': '服务器没有应答,请检查入参'}`, the request never reached the interface layer — it's a network/connection or parameter format error. The test should fail immediately with the actual error, not silently pass or continue.

## Affected Keywords

All API-call keywords in `common.robot` that use `Call Api By Func Id`, `Call Api By Func Id With Remove`, `Call Api By Func Id With Empty`:

- `全部字段缺失`
- `必填字段缺失`
- `非必填字段不传`
- `非必填字段传空值`

## Fix Pattern

Add after `${msg_code}` / `${msg_text}` are extracted and before any other assertions:

```robot
# msgcode=-1 means request never reached interface layer — fail fast
Run Keyword If    ${msg_code} == -1
...    Fail    请求未到达接口层，msgcode=-1, msgtext=${msg_text}
```

## Example (full keyword)

```robot
非必填字段不传
    [Arguments]    ${func_id}    ${field_name}
    ${fix_id}=    Get FIX ID From English Name    ${func_id}    ${field_name}
    ${cn_name}=    获取字段中文名    ${func_id}    ${field_name}
    ${params}=    Get All Base Params    ${func_id}
    ${ret}=    Call Api By Func Id With Remove    ${func_id}    ${params}    ${fix_id}
    ${msg_code}=    Get From Dictionary    ${ret}    msgcode
    ${msg_text}=    Get From Dictionary    ${ret}    msgtext
    # msgcode=-1 表示请求未到达接口层（服务器无应答/入参格式错误），直接失败
    Run Keyword If    ${msg_code} == -1
    ...    Fail    请求未到达接口层，msgcode=-1, msgtext=${msg_text}
    Should Not Be Equal As Integers    ${msg_code}    2101
    # 非必填字段不传时，若服务器返回-243003，则msgtext中必须含该字段中文名
    Run Keyword If    ${msg_code} == -243003
    ...    Should Contain    ${msg_text}    ${cn_name}
```

## Related Error Codes

| msgcode | Meaning | Action |
|---------|---------|--------|
| -1 | Server no response / parameter format error | `Fail` immediately |
| 2101 | Unauthorized | `Should Not Be Equal As Integers` (known server config issue, not test failure) |
| -243003 | Required field missing | Continue with field-name-in-msgtext assertion |
