# openpyxl Excel corruption workaround

## Symptom

`pd.read_excel()` or `openpyxl.load_workbook()` raises:

```
TypeError: expected <class 'openpyxl.styles.fills.Fill'>
```

This happens when `xl/styles.xml` inside the `.xlsx` ZIP has malformed `<fills>` elements — specifically a `<fill>` child nested inside another `<fill>` (a known issue with certain Chinese Office suite exports).

## Fix

```python
import zipfile, re, shutil

def fix_excel_corrupted_fills(file_path, fixed_path=None):
    """Fix malformed fills in Excel styles.xml."""
    if fixed_path is None:
        fixed_path = file_path + ".fixed.xlsx"

    shutil.copy2(file_path, file_path + ".bak")

    with zipfile.ZipFile(file_path, 'r') as z:
        styles_content = z.read("xl/styles.xml").decode('utf-8')

    # Replace fills with clean minimal version (only 2 standard fills)
    fixed_fills = '<fills count="2"><fill><patternFill patternType="none"/></fill><fill><patternFill patternType="gray125"/></fill></fills>'
    styles_fixed = re.sub(r'<fills count="\d+">.*?</fills>', fixed_fills, styles_content, flags=re.DOTALL)

    with zipfile.ZipFile(file_path, 'r') as zin:
        with zipfile.ZipFile(fixed_path, 'w', zipfile.ZIP_DEFLATED) as zout:
            for item in zin.namelist():
                if item == "xl/styles.xml":
                    zout.writestr(item, styles_fixed.encode('utf-8'))
                else:
                    zout.writestr(item, zin.read(item))

    return fixed_path  # Use this path for load_workbook(data_only=True)
```

## Files encountered with this issue

- `E:\金证上海总部\中金财富新策略执行平台\【中金财富】新策略平台接口转换_20260525.xlsx` — corrupted fills, fixed 2026-05-25
