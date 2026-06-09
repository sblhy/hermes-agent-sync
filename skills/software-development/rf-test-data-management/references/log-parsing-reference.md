# MaCliApiTest Log Parsing Reference

## Log format

Each API call produces 4 lines (sometimes 3 if request JSON is on the same line as sync call begin):

```
[20260608-164109][      846536][ 48380- 26228][     2] sync call begin:send request msg success, funcid:10323001, msgid:..., size:312, handle:...
[20260608-164109][      846548][ 48380- 26228][     1] 000003120457 MAP01BR0 ...03706{"8810":"108710000401","8811":"1",...}
[20260608-164110][      229443][ 48380- 26228][     1] 006129860457 MAP01BA0 ...03706{"t0":[{...}],"t1":[{...}]}
[20260608-164110][      778849][ 48380- 26228][     2] sync call end:receive answer msg success, funcid:10323001, ...
```

Or for failures:
```
[20260608-174302][      362289][ 48380- 44292][     8] receive answer message fail, funcid:10303131, msgid:..., code:101, msg:reconnect failed...
```

## Key patterns

| Pattern | Regex | Description |
|---------|-------|-------------|
| funcid | `funcid:(\d+)` | Interface ID (5-8 digits) |
| Request JSON | `03706(\{.*\})` on line with `8810` key | Fixed + business input params |
| Response JSON | `03706(\{.*\})` on line with `t0` key | Response with status and data arrays |
| Failure | `receive answer message fail.*funcid:(\d+).*code:(\d+)` | Connection/timeout errors |

## Fixed param set (always present in request, excluded from BIZ extraction)

```python
FIXED_PARAMS = {'8810','8811','8812','8813','8815','8821','8826','8920','8902','8899','8901','8911'}
```

## Log rotation

The log file `maCliApi0000.log` is rotated by the API tool. A typical full-session log is 3-4MB with 30+ interfaces and 200+ calls. After rotation, the file shrinks to 80-100KB with only the most recent calls.

**Check file size** before parsing:
- `< 200KB` → recent short session, limited data
- `> 1MB` → full session, good extraction candidate

## Encoding

The log file uses **GBK** encoding. Always open with `encoding='gbk', errors='ignore'`.

## Service status codes (response t0)

| 8817 | 8819 | Meaning |
|------|------|---------|
| 0 | 业务运行正常 | Success |
| 0 | 业务请求已接受 | Accepted (async) |
| 100 | 没有查询结果 | Empty result |
| 11001 | 资金账户为非普通账户 | Account type error |
