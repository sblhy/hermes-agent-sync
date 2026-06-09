---
name: systematic-debugging
description: "4-phase root cause debugging: understand bugs before fixing."
version: 1.2.0
author: Hermes Agent (adapted from obra/superpowers)
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [debugging, troubleshooting, problem-solving, root-cause, investigation]
    related_skills: [test-driven-development, writing-plans, subagent-driven-development]
---

# Systematic Debugging

## Overview

Random fixes waste time and create new bugs. Quick patches mask underlying issues.

**Core principle:** ALWAYS find root cause before attempting fixes. Symptom fixes are failure.

**Violating the letter of this process is violating the spirit of debugging.**

## The Iron Law

```
NO FIXES WITHOUT ROOT CAUSE INVESTIGATION FIRST
```

If you haven't completed Phase 1, you cannot propose fixes.

## When to Use

Use for ANY technical issue:
- Test failures
- Bugs in production
- Unexpected behavior
- Performance problems
- Build failures
- Integration issues

**Use this ESPECIALLY when:**
- Under time pressure (emergencies make guessing tempting)
- "Just one quick fix" seems obvious
- You've already tried multiple fixes
- Previous fix didn't work
- You don't fully understand the issue

**Don't skip when:**
- Issue seems simple (simple bugs have root causes too)
- You're in a hurry (rushing guarantees rework)
- Someone wants it fixed NOW (systematic is faster than thrashing)

## The Four Phases

You MUST complete each phase before proceeding to the next.

---

## Phase 1: Root Cause Investigation

**BEFORE attempting ANY fix:**

### 1. Read Error Messages Carefully

- Don't skip past errors or warnings
- They often contain the exact solution
- Read stack traces completely
- Note line numbers, file paths, error codes

**Action:** Use `read_file` on the relevant source files. Use `search_files` to find the error string in the codebase.

### 2. Reproduce Consistently

- Can you trigger it reliably?
- What are the exact steps?
- Does it happen every time?
- If not reproducible → gather more data, don't guess

**Action:** Use the `terminal` tool to run the failing test or trigger the bug:

```bash
# Run specific failing test
pytest tests/test_module.py::test_name -v

# Run with verbose output
pytest tests/test_module.py -v --tb=long
```

### 3. Check Recent Changes

- What changed that could cause this?
- Git diff, recent commits
- New dependencies, config changes

**Action:**

```bash
# Recent commits
git log --oneline -10

# Uncommitted changes
git diff

# Changes in specific file
git log -p --follow src/problematic_file.py | head -100
```

### 4. Gather Evidence in Multi-Component Systems

**WHEN system has multiple components (API → service → database, CI → build → deploy):**

**BEFORE proposing fixes, add diagnostic instrumentation:**

For EACH component boundary:
- Log what data enters the component
- Log what data exits the component
- Verify environment/config propagation
- Check state at each layer

Run once to gather evidence showing WHERE it breaks.
THEN analyze evidence to identify the failing component.
THEN investigate that specific component.

### 5. Trace Data Flow — Don't Stop at the First Crash

**WHEN error is deep in the call stack:**

- Where does the bad value originate?
- What called this function with the bad value?
- **Keep tracing upstream until you find the source**
- Fix at the source, not at the symptom

**Common mistake:** stopping at the first exception visible in a stack trace and patching that location, without checking whether the exception actually originated there or was raised deeper in a called function. If function A calls B, and B calls C where `getattr(None, 'attr')` raises `AttributeError`, the fix is NOT in C (C is fine) — it's upstream in A/B which passed None to a function that can't handle it.

**Action:** Use `search_files` to trace references:

```python
# Find where the function is called
search_files("function_name(", path="src/", file_glob="*.py")

# Find where the variable is set
search_files("variable_name\\s*=", path="src/", file_glob="*.py")
```

### Phase 1 Completion Checklist

- [ ] Error messages fully read and understood
- [ ] Issue reproduced consistently
- [ ] Recent changes identified and reviewed
- [ ] Evidence gathered (logs, state, data flow)
- [ ] Problem isolated to specific component/code
- [ ] Root cause hypothesis formed

**STOP:** Do not proceed to Phase 2 until you understand WHY it's happening.

---

## Common Pitfall #1: pip Shows Installed but Module Files Missing

**Symptom:** `pip show <package>` reports the package installed (version X.X, Location: site-packages), but `import package` fails with `ModuleNotFoundError` or `ImportError`, and the package's `__init__.py` (or other core files) do not exist on disk.

**Root cause:** pip installation was interrupted or corrupted — dist-info metadata survived but actual package files are absent or truncated. Common after interrupted installs, pip version mismatches, or custom installers.

**Diagnosis steps (in order):**

1. `pip show <package>` — confirm location and version reported
2. `ls <site-packages>/<package>/` — check if actual module files exist. **Corruption signatures:**
   - Entire directory empty or only stray subdirs like `homebrew/` remain (all `.py` files gone)
   - `__init__.py` present but `version.py` missing
   - `.pyc` files present but corresponding `.py` sources gone
3. `cat <site-packages>/<package>-<version>.dist-info/RECORD` — lists every file that SHOULD be installed; compare against what's actually on disk
4. `import package` then `from package.version import parse` — if `__init__.py` loads but submodule import fails = partial corruption
5. `pip check <package>` may show OK even when files are missing — do NOT trust it alone

**Fix:** Force-reinstall to re-download and extract all files:

```bash
pip install --force-reinstall <package>==<version>
```

Or if version is unknown:
```bash
pip install --force-reinstall $(pip show <package> | grep ^Name: | cut -d' ' -f2)
```

**After fix:** verify `import package; from package.version import parse` succeeds.

**Why not just pip uninstall + install:** `pip uninstall` may fail if dist-info is incomplete; `--force-reinstall` bypasses the uninstall step and re-extracts from the wheel.

**Do NOT capture as a tool failure.** This is an environment/package-manager state issue, not a permanent tool defect.

## Common Pitfall #2: `import X` Succeeds but `from X.submodule import Y` Fails (Namespace Package Shadowing)

**Symptom:** `import <package>` returns without error, but `from <package>.<submodule> import <name>` raises `ModuleNotFoundError: No module named '<package>.<submodule>'`. `pip show` reports the package installed normally.

**Root cause:** The package directory on disk contains none of its expected `.py` files — only stray artifacts (e.g. a `homebrew/` subdir from another tool). Python finds the directory and loads it as a **namespace package** (a directory without `__init__.py`). The top-level `import X` appears to succeed because the namespace loader attaches silently, but no actual submodules exist to import from.

This is a partial corruption or cross-contamination: pip's wheel extraction was interrupted, or a stale unrelated directory with the same name shadows the real package.

**Diagnosis — exact Python checks (in order):**

```python
import <package>

# 1. Check spec type — NamespaceLoader = empty directory
print(<package>.__spec__)
# → ModuleSpec(loader=NamespaceLoader(...)) ← THE KEY SIGNATURE

# 2. Check __file__ — None for namespace packages
print(<package>.__file__)
# → None  ← never valid for a real package

# 3. Find the package on disk
print(<package>.__path__)
# → NamespacePath(['C:\\Python311\\Lib\\site-packages\\<package>'])

# 4. Inspect directory contents
import os
print(os.listdir(<package>.__path__[0]))
# → ['homebrew'] or []  ← NO .py files

# 5. Confirm submodule can never be found
import importlib
print(importlib.util.find_spec('<package>.<submodule>'))
# → None  ← confirms submodule doesn't exist
```

**Contrast with a healthy package:**

```python
import packaging; print(packaging.__spec__)
# → ModuleSpec(..., loader=<_frozen_importlib_external.SourceFileLoader...>)
print(packaging.__file__)
# → C:\Python311\Lib\site-packages\packaging\__init__.py
os.listdir(packaging.__path__[0])
# → ['__init__.py', '__pycache__', 'version.py', 'specifiers.py', ...]
```

**Shortcut one-liner (checks #1 + #2 simultaneously):**

```bash
python -c "import packaging; print(type(packaging.__spec__.loader).__name__, packaging.__file__)"
# → NamespaceLoader None  ← bad
# → SourceFileLoader C:\...\packaging\__init__.py  ← good
```

**Fix:** Same as Pitfall #1 — force-reinstall:

```bash
pip install --force-reinstall <package>
```

**After-fix verification:**
```bash
python -c "from <package>.<submodule> import <name>; print('OK')"
```

**Key insight:** `import X` succeeding is NOT proof the package is intact. Trust submodule imports, or check `__spec__` / `__file__`. A namespace package is indistinguishable from a real package at `import` time but has zero functionality.

**Real-world example (RIDE GUI crash):** The `packaging` package's directory at `site-packages/packaging/` contained only a `homebrew/` subfolder and no `.py` files. `import packaging` worked as a namespace package, but `from packaging.version import parse` raised `ModuleNotFoundError`. RIDE's `versioncomparator.py` imported this, causing the entire application to crash silently (no console output with `pythonw.exe`). Running RIDE with `python.exe` instead of `pythonw.exe` revealed the traceback.

**Do NOT capture as a tool failure.** This is an environment/package-manager state issue, not a permanent tool defect.

---

## Phase 2: Pattern Analysis

**Find the pattern before fixing:**

### 1. Find Working Examples

- Locate similar working code in the same codebase
- What works that's similar to what's broken?

**Action:** Use `search_files` to find comparable patterns:

```python
search_files("similar_pattern", path="src/", file_glob="*.py")
```

### 2. Compare Against References

- If implementing a pattern, read the reference implementation COMPLETELY
- Don't skim — read every line
- Understand the pattern fully before applying

### 3. Identify Differences

- What's different between working and broken?
- List every difference, however small
- Don't assume "that can't matter"

### 4. Understand Dependencies

- What other components does this need?
- What settings, config, environment?
- What assumptions does it make?

---

## Phase 3: Hypothesis and Testing

**Scientific method:**

### 1. Form a Single Hypothesis

- State clearly: "I think X is the root cause because Y"
- Write it down
- Be specific, not vague

### 2. Test Minimally

- Make the SMALLEST possible change to test the hypothesis
- One variable at a time
- Don't fix multiple things at once

### 3. Verify Before Continuing

- Did it work? → Phase 4
- Didn't work? → Form NEW hypothesis
- DON'T add more fixes on top

### 4. When You Don't Know

- Say "I don't understand X"
- Don't pretend to know
- Ask the user for help
- Research more

---

## Phase 4: Implementation

**Fix the root cause, not the symptom:**

### 1. Create Failing Test Case

- Simplest possible reproduction
- Automated test if possible
- MUST have before fixing
- Use the `test-driven-development` skill

### 2. Implement Single Fix

- Address the root cause identified
- ONE change at a time
- No "while I'm here" improvements
- No bundled refactoring

### 3. Verify Fix

```bash
# Run the specific regression test
pytest tests/test_module.py::test_regression -v

# Run full suite — no regressions
pytest tests/ -q
```

### 4. If Fix Doesn't Work — The Rule of Three

- **STOP.**
- Count: How many fixes have you tried?
- If < 3: Return to Phase 1, re-analyze with new information
- **If ≥ 3: STOP and question the architecture (step 5 below)**
- DON'T attempt Fix #4 without architectural discussion

### 5. If 3+ Fixes Failed: Question Architecture

**Pattern indicating an architectural problem:**
- Each fix reveals new shared state/coupling in a different place
- Fixes require "massive refactoring" to implement
- Each fix creates new symptoms elsewhere

**STOP and question fundamentals:**
- Is this pattern fundamentally sound?
- Are we "sticking with it through sheer inertia"?
- Should we refactor the architecture vs. continue fixing symptoms?

**Discuss with the user before attempting more fixes.**

This is NOT a failed hypothesis — this is a wrong architecture.

---

## Red Flags — STOP and Follow Process

If you catch yourself thinking:
- "Quick fix for now, investigate later"
- "Just try changing X and see if it works"
- "Add multiple changes, run tests"
- "Skip the test, I'll manually verify"
- "It's probably X, let me fix that"
- "I don't fully understand but this might work"
- "Pattern says X but I'll adapt it differently"
- "Here are the main problems: [lists fixes without investigation]"
- Proposing solutions before tracing data flow
- **"One more fix attempt" (when already tried 2+)**
- **Each fix reveals a new problem in a different place**

**ALL of these mean: STOP. Return to Phase 1.**

**If 3+ fixes failed:** Question the architecture (Phase 4 step 5).

## Common Rationalizations

| Excuse | Reality |
|--------|---------|
| "Issue is simple, don't need process" | Simple issues have root causes too. Process is fast for simple bugs. |
| "Emergency, no time for process" | Systematic debugging is FASTER than guess-and-check thrashing. |
| "Just try this first, then investigate" | First fix sets the pattern. Do it right from the start. |
| "I'll write test after confirming fix works" | Untested fixes don't stick. Test first proves it. |
| "Multiple fixes at once saves time" | Can't isolate what worked. Causes new bugs. |
| "It works in Python so it works in Robot" | Dynamic API and direct Python calls have different argument-passing semantics. Always test via `robot --output NONE --report NONE --log NONE` first. |
| "JSON serialization works in Python" | RF uses DotDict (not plain dict). Libraries that do `json.loads(dict_var)` fail on DotDict — needs `json.dumps(dict(dict_var))` first. |
| "It works in Python so it works in Robot" | Dynamic API and direct Python calls have different argument-passing semantics. Always test via `robot --output NONE --report NONE --log NONE` first. |
| "JSON serialization works in Python" | RF uses DotDict (not plain dict). Libraries that do `json.loads(dict_var)` fail on DotDict — needs `json.dumps(dict(dict_var))` first. |
| "Reference too long, I'll adapt the pattern" | Partial understanding guarantees bugs. Read it completely. |
| "I see the problem, let me fix it" | Seeing symptoms ≠ understanding root cause. |
| "One more fix attempt" (after 2+ failures) | 3+ failures = architectural problem. Question the pattern, don't fix again. |

## Quick Reference

| Phase | Key Activities | Success Criteria |
|-------|---------------|------------------|
| **1. Root Cause** | Read errors, reproduce, check changes, gather evidence, trace data flow | Understand WHAT and WHY |
| **2. Pattern** | Find working examples, compare, identify differences | Know what's different |
| **3. Hypothesis** | Form theory, test minimally, one variable at a time | Confirmed or new hypothesis |
| **4. Implementation** | Create regression test, fix root cause, verify | Bug resolved, all tests pass |

## GUI Application Startup Diagnostics

**Pattern:** When debugging GUI apps (e.g., RIDE, wxPython apps) that fail to launch:

- **Always test with `python.exe` first** (console window) to see crash output — `pythonw.exe` (no console) swallows all tracebacks
- Launch via subprocess with `stdout=PIPE, stderr=PIPE` and a short timeout (10s)
- **Process still alive after timeout = GUI launched successfully** (main thread waiting on GUI event loop)
- Process exited immediately = crash, inspect `stdout`/`stderr`
- `TimeoutExpired` exception = expected for GUI apps, not an error — catch it and kill the process
- **Common silent crash:** namespace package shadowing (see Pitfall #2) causes import failures that silently kill pythonw. Always capture stderr.

**RIDE bundled RF version mismatch — secondary crash masking real error:**

RIDE ships its own RF copy in `robotide/lib/robot/` (e.g. RF 7.0.1 while system has RF 6.1.1). When a test library import fails, the error chain is:

```
TestLibrary.create_handlers() → _try_to_create_handler() catches DataError
  → _report_adding_keyword_failed()
    → LOGGER.write() → _writer.error() → _stderr.error()
      → highlighting.write() → console_encode(text, stream=None)
        → getattr(None, 'encoding', None)  ← SECONDARY CRASH HERE
```

In RIDE's non-TTY subprocess, `sys.__stderr__` is `None`, so `self.stream` in `highlighting.py`'s `HighlightingStream` is `None`. The secondary crash happens in `HighlightingStream.write()` when it calls `console_encode(text, stream=None)` — `console_encode` internally calls `getattr(None, 'encoding', None)` which raises `AttributeError`. This completely masks the real library import error.

**Fix (4 guards needed):** Patch `robotide/lib/robot/output/console/highlighting.py`:
- `__init__`: pass non-None fallback to `_get_highlighter` so the highlighter initializes correctly
- `write()`: `if self.stream is None: return` — **critical**; without this, `console_encode` crashes before `_write` is reached
- `_write()`: guard with `if self.stream is None: return`
- `flush()`: guard with `if self.stream is not None: self.stream.flush()`

> See `references/ride-highlighting-patch.md` for the complete patch content, DotDict serialization pattern, [Documentation] spacing rule, and CR/LF line ending fix.

## Server Thread Dump Analysis (gstack)

When analyzing `gstack` / GDB thread backtrace dumps from server processes (e.g. maServer):

- **Classify** each thread by its top frame (futex_wait=idle, epoll_wait=IO idle, recv/read=blocked IO, vfprintf=error logging, etc.)
- Most threads in futex/epoll/nanosleep is **normal** — focus on the few non-idle ones
- **Read the full call chain** (not just #0): frame #3-#5 tells you which application component is active
- **Compare multiple snapshots**: same thread on same stack = stuck; changed state = progressing
- Key KSMP patterns: `GetServiceParam` with errMsg = config missing; `KCXP_GetM` = waiting for messages; `LoadParamFromKv` = KV config loading

Full workflow and analysis script in `references/gstack-thread-analysis.md`.

## Hermes Agent Integration

### Investigation Tools

Use these Hermes tools during Phase 1:

- **`search_files`** — Find error strings, trace function calls, locate patterns
- **`read_file`** — Read source code with line numbers for precise analysis
- **`terminal`** — Run tests, check git history, reproduce bugs
- **`web_search`/`web_extract`** — Research error messages, library docs

### With delegate_task

For complex multi-component debugging, dispatch investigation subagents:

```python
delegate_task(
    goal="Investigate why [specific test/behavior] fails",
    context="""
    Follow systematic-debugging skill:
    1. Read the error message carefully
    2. Reproduce the issue
    3. Trace the data flow to find root cause
    4. Report findings — do NOT fix yet

    Error: [paste full error]
    File: [path to failing code]
    Test command: [exact command]
    """,
    toolsets=['terminal', 'file']
)
```

### With test-driven-development

When fixing bugs:
1. Write a test that reproduces the bug (RED)
2. Debug systematically to find root cause
3. Fix the root cause (GREEN)
4. The test proves the fix and prevents regression

## Real-World Impact

From debugging sessions:
- Systematic approach: 15-30 minutes to fix
- Random fixes approach: 2-3 hours of thrashing
- First-time fix rate: 95% vs 40%
- New bugs introduced: Near zero vs common

**No shortcuts. No guessing. Systematic always wins.**
