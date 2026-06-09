---
name: api-adapter-layer
description: "Write adapter/compatibility layers that wrap one API (or library) to match the interface of another — for porting, migration, or providing a consistent facade."
version: 1.0.0
author: Hermes Agent
license: MIT
platforms: [windows, linux]
metadata:
  hermes:
    tags: [adapter, wrapper, compatibility, facade, porting, migration, shim, compatibility-layer]
    related_skills: [spike, systematic-debugging, writing-plans]
---

# API Adapter Layer

Use this skill when the user wants to **wrap one API to match the interface of another** — either because they're migrating to a new library, porting between platforms, or providing a facade that an existing codebase already depends on.

## When to use this

- Porting code from Linux to Windows (or vice versa) where the API surface is similar but signatures differ
- Providing a Python package facade over a native DLL / ctypes bindings
- Creating a shim so existing Robot Framework / pytest / unittest test suites run against a new backend without modification
- Wrapping a vendor SDK with a friendlier or different interface

## Core pattern

The adapter always follows this topology:

```
Consumer code (tests, other modules)
    ↓ calls
Adapter (wraps new API, exposes old interface)
    ↓ calls
New API / New Library
```

The adapter is the **only thing that changes** when porting. The consumer code is preserved.

## Workflow

### 1. Understand both APIs exhaustively before writing any code

Read everything available in both APIs:
- For the **source API**: read the full library, all return paths, error handling, parameter types
- For the **target API**: read the full library, all return paths, parameter types, what defaults are safe

Key questions to answer in this phase:
- What is the **return value shape** of each? (dict? tuple? list? exceptions?)
- Are **parameters passed by name (kwargs), positional, or both**?
- Are **field names** the same, or do they need mapping?
- Does one API manage connection lifecycle and the other doesn't?
- Are **error codes / exceptions** the same?
- What **encoding** does each use? (UTF-8? GBK? Latin-1?)

> **Critical**: If you skip this phase and start writing code, you will have to rewrite it. The return shape difference alone typically requires a full adapter rewrite.

### 2. Identify the gap: what specifically differs

Make a comparison table:

| Dimension | Source API (old) | Target API (new) | Gap? |
|-----------|-----------------|-----------------|------|
| Function signature | `call_api(func_id, params)` | `ma_cli_call_test(server, funcid, fixpram, unfixpram, ...)` | Different |
| Return shape | `[ret_code, msg_code, msg_text]` | `{'msgcode': 0, 'body': ...}` | Different |
| Parameter names | field name strings (`"cl_strategy_no"`) | numeric IDs (`"60000"`) | Needs mapping |
| Connection model | init/open/close | each-call独立建连 | Different |

### 3. Design the adapter

Decide:
- Which interface to preserve? (usually the source/old one, since consumer code depends on it)
- Where does the data-mapping live? (field name → numeric ID, use a YAML or dict lookup)
- How to handle connection lifecycle differences?
- What translation happens at each boundary?

### 4. Build and verify

Write the adapter, then:
1. Import-test: confirm the module loads without errors
2. Method-test: call each keyword/function directly from Python (not through the consumer layer)
3. Integration-test: run the actual consumer code if possible

### Alternative: Direct use (no adapter)
If the target library is already a Robot Framework keyword library, the consumer RF files
can be converted to call the target keywords directly — no adapter needed. This is simpler
and avoids maintaining a shim layer. *(The referenced case study — a MaCliApi Windows migration — was
archived in 2026-05 as a session-closed artifact; the class-level pattern remains valid.)*

## Key pitfalls

### Return shape mismatch is the most common bug
If the source returns `[ret_code, msg_code, msg_text]` and the new returns `{'msgcode': ..., 'body': ...}`:
- Extract the equivalent fields
- Return the **same shape** the consumer expects
- Do not change the consumer code

### Robot Framework dict variable format
`&{VAR}` must have NO leading whitespace after `&{`. Writing `&{ 12000001_FIELD_MAP }`
with a space causes "Invalid variable" errors at parse time. Always write `&{12000001_FIELD_MAP}`.

### Boolean parameters from Robot Framework
Robot Framework passes Python booleans (`True`/`False`), not strings (`'True'`/`'False'`). If your adapter accepts `required_only` as a string parameter and does `.lower()`, it will crash when called from RF with a boolean.

Fix: guard with `isinstance(x, bool)` before calling string methods.

### Field name → numeric ID mapping
When the new API requires numeric IDs where the source uses field names, store the mapping
in Robot Framework variable tables (`&{FIELD_MAP}` dicts) inside a `.robot` resource file
rather than in external YAML — this avoids extra file I/O at runtime.

### Fixpram / unfixpram split logic
When the new API requires splitting parameters into two dicts (`fixpram` vs `unfixpram`), use a fixed set of known field ID prefixes (e.g., `'88'` prefix → `fixpram`, everything else → `unfixpram`).

## Reference

### Robot Framework dynamic library signature pattern

For an RF library to work with `Library XXX` importing, it must expose:
- `get_keyword_names()` → list of method names
- `run_keyword(name, args, kwargs)` → calls the method

Or simply define methods directly on the class — RF discovers them via `dir()`.

For a class-based library like `MaCliApiLibrary`, define methods on the class. RF will find them automatically.

### YAML data file loading
```python
_DATA_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data')

def _load_yaml(filename):
    path = os.path.join(_DATA_DIR, filename)
    with open(path, 'r', encoding='utf-8') as f:
        return yaml.safe_load(f)
```
