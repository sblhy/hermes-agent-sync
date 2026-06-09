# KCOS/SES Project Search Pattern

When investigating domain logic in the KCOS/KSMP project (e.g. "which
securities support STK_BIZ=184"), use this search order. All searches run
via `execute_code` + `os.walk` to avoid sandbox quirks (see SKILL.md).

## Key file locations (CICC/金证 project)

| File | Path | Purpose |
|------|------|---------|
| SYS_DD_ITEM.sql | `中金财富新策略执行平台/SYS_DD_ITEM.sql` | Data dictionary: STK_BIZ, BIZ_CODE, STK_CLS, etc. |
| Interface docs (XML) | `malbmtest/MaCliApiTest_20260608/*.xml` | FIX field mappings, funcid definitions |
| KCOS frontend views | `KCOS流水线包/KCOS1.2.9.9全量版本/web/.../viewConf/` | UI field bindings, dropdown data sources |
| KCOS business expressions | `KCOS流水线包/.../bexConf/` | bex_code → KBOS.xxx mappings |
| KCOS atom services | `KCOS流水线包/.../atomConf/` | Atomic service definitions |
| ETF-specific views | `viewConf/ygt-xone-etf-view.xml`, `ygt-win-eft-purchase-view.xml` | ETF subscription UI |
| knowledge_base | `中金财富新策略执行平台/knowledge_base.md` | High-level interface catalog (574 interfaces) |

## Search pattern

1. **Start with data dictionary.** Search `SYS_DD_ITEM.sql` for the
   business code (e.g. `STK_BIZ '184'`, `BIZ_CODE '292007'`). This gives
   you the code→name mapping.

2. **Trace to interfaces.** Search `malbmtest/MaCliApiTest*/*.xml` for
   the funcid or business name. Interface docs show FIX field mappings.

3. **Find UI views.** Search `viewConf/` for the STK_BIZ code or bex
   code. Views show which fields are exposed and their data sources
   (`edt_dict`, `edt_data`, `edt_req`).

4. **Check business expressions.** Search `bexConf/` for the interface
   funcid (e.g. `10302017`) to find the bex_code→KBOS mapping.

## Common codes (CICC 中金财富)

- STK_BIZ '184' = ETF网下股票认购
- STK_BIZ '180' = ETF网下现金认购
- STK_BIZ '183' = ETF网上现金认购
- STK_CLS 'D' = ETF基金
- BIZ_CODE '292007/292008/292009' = ETF网下认购委托 CRUD
- KCOS funcid 10302017 = ETF网下认购申请撤单
- KCOS funcid 10302018 = ETF网下现金认购委托申报(网下转网上)
- KCOS funcid 10303007 = ETF网下认购申请查询
- KCOS funcid 10306010 = ETF网下认购委托上传

## execute_code search template

```python
import os, re

base = r"E:\金证上海总部"
keywords = ["关键词1", "关键词2"]

for root, dirs, files in os.walk(base):
    dirs[:] = [d for d in dirs if d not in ('.git', '__pycache__', '.hermes')]
    for f in files:
        ext = os.path.splitext(f)[1].lower()
        if ext not in ('.py', '.xml', '.sql', '.md', '.txt', '.java'):
            continue
        fpath = os.path.join(root, f)
        try:
            with open(fpath, 'r', encoding='utf-8', errors='ignore') as fh:
                content = fh.read()
        except:
            continue
        for kw in keywords:
            if kw in content:
                print(f"  [{kw}] {os.path.relpath(fpath, base)}")
                break
```

For large directories, narrow the `base` to a specific subproject
(e.g. `中金财富新策略执行平台`, `KCOS流水线包`, `malbmtest`).
