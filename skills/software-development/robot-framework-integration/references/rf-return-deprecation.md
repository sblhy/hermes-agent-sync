# RF 6.x [Return] Deprecation Fix

## Problem
RF 6 deprecated the `[Return]` setting in keywords. Warning:
```
[ WARN ] Error in file '...' on line N: The '[Return]' setting is deprecated.
Use the 'RETURN' statement instead.
```

## Fix
Plain-text replace across all .robot files:
- `\t[Return]` → `\tRETURN` (with tab indent, preserving arguments)
- All arguments and indentation remain unchanged

## Scope (2026-05 session)
- `field_definitions.robot`: 71 occurrences
- `common.robot`: 10 occurrences
- `business_keywords.robot`: 46 occurrences
- **Total: 127 occurrences replaced**

## Verification
```bash
# Count remaining [Return] in all .robot files
grep -c "[Return]" *.robot
# Should return 0

# Count RETURN statements
grep -c "	RETURN " *.robot
# Should equal original [Return] count
```
