# Pitfall: KCOS XML Fields Missing `type` Attribute

## Problem

KCOS XML (e.g. `KCOS_27接口提取.xml`) stores field definitions **without a `type` attribute** on `<in>`/`<out>` elements:

```xml
<in name="资产账户_CUACCT_CODE" fix="8920" value=""/>
```

KS4 SES XML (`KS4_SES_策略业务接口.xml`) has the `type` attribute:

```xml
<in name="资金账户_cash_acct" fix="10025" type="VARCHAR(20)" value=""/>
```

When generating `field_definitions.robot` from merged XML without handling this, the resulting line:
```
Set To Dictionary    ${type_map}    8920
```
is **missing the value**, causing at runtime:
```
ValueError: Adding data to a dictionary failed. There should be even number of key-value-pairs.
```

## Fix

When parsing KCOS XML, default the type to `VARCHAR(64)`:

```python
ftype = field.get('type', '') or 'VARCHAR(64)'
```

## Verification

After generating `field_definitions.robot`, grep for incomplete type_map lines:
```bash
grep 'Set To Dictionary.*\$\{type_map\}.*[^ ]$' field_definitions.robot
```
Should return zero matches.

## Related Files

- Source XMLs:
  - `KS4_SES_策略业务接口.xml` — has `type` attribute
  - `KCOS_27接口提取.xml` — missing `type` attribute
- Generated: `field_definitions.robot` — merged, all interfaces
