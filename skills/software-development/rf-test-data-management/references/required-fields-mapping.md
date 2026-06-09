# Required Field Mappings for Negative Test Cases

Per-interface list of (fixid, field_name) pairs. Used to generate "缺少XXX" negative test cases in business test files.

```python
REQUIRED_FIELDS = {
    '10301105': [('8987', '账户类型')],
    '10302010': [('40', '业务行为'), ('8902', '客户代码'), ('8920', '资产账户')],
    '10303001': [('8902', '客户代码')],
    '10303005': [('8902', '客户代码')],
    '10303131': [('9084', '密码')],
    '10305107': [('448', '股东代码'), ('48', '证券代码')],
    '10309005': [('8902', '客户代码')],
    '10321001': [],   # query-only, no required biz fields
    '10321004': [],
    '10321010': [],
    '10322001': [('15', '币种')],
    '10323001': [('8920', '资产账户')],
    '10323006': [('15', '币种')],
    '10323009': [('8902', '客户代码')],
    '10323074': [('15', '币种')],
    '10388101': [('38', '委托数量'), ('40', '业务活动'), ('48', '证券代码'), ('44', '委托价格')],
}
```

## Adding new interfaces

1. Identify required business fields from the interface XML definition (`KS4_SES_策略业务接口.xml` for 12-series, `KCOS*文档.xml` for 103-series)
2. Look for `<in require="true".../>` or `fix="NNN"` with non-optional semantics
3. Add entry to the dict above
4. Fields that are in fixpram (8810-8920 range) are handled by `Get XXX Fix Params` and don't need negative "缺少" tests — they're always present
