# WSL2 vs git-bash — Diagnosing Which Shell Sandbox You're In

> Reference for `hermes-terminal-windows-sandbox-quirks`. Add as a
> `references/` doc; the umbrella SKILL.md should point here.

When the terminal sandbox cd bug fires (`cd E:\: No such file or
directory`), the *underlying* shell matters for choosing the right
path translation. As of 2026-06-03, the user host is **WSL2**, not
git-bash. This changed the recovery recipe and is worth pinning.

---

## Quick diagnostic — which shell am I in?

From `execute_code` (bypasses the bash-injection path, so always works):

```python
import subprocess
r = subprocess.run(
    ["bash", "-c", "mount | head -50"],
    capture_output=True, text=True
)
print(r.stdout)
```

Read the mount table:

- **`none on /usr/lib/modules/...` and `/dev/sdc on / type ext4`** →
  WSL2 (Linux kernel running under WSL). Drives mounted via drvfs at
  `/mnt/<letter>/` (e.g. `C:\` → `/mnt/c`, `E:\` → `/mnt/e`).
- **`C:\ on / type 9p` only** → standard WSL, drives still at
  `/mnt/<letter>/`.
- **No drvfs mounts, but `/c`, `/e` exist** → git-bash / MSYS2.
  Drives at `/<lowercase-letter>/` (e.g. `E:\` → `/e`).
- **No mounts at all for the Windows drive** → Cygwin or restricted
  sandbox; can't reach Windows files, must use `execute_code` +
  `open()` for everything.

The `which soffice` / `which antiword` family of "is tool X
installed" probes is **useless on Windows** because `which` doesn't
exist as a binary. Use `subprocess.run(["bash", "-c", "type -p X"])`
or just try the import directly.

## Why this matters for path translation

The two environments need different POSIX-style paths to the same
Windows file:

| Windows | WSL2 (this user) | git-bash |
| --- | --- | --- |
| `E:\金证上海总部\策略执行` | `/mnt/e/金证上海总部/策略执行` | `/e/金证上海总部/策略执行` |
| `C:\Users\li527\Desktop` | `/mnt/c/Users/li527/Desktop` | `/c/Users/li527/Desktop` |

If you guess wrong, you'll see:

```
ls: cannot access '/e/金证上海总部/...': No such file or directory
```

**Fix:** if `/mnt/<letter>/` is empty, you're not in WSL2. Re-run
the diagnostic and try `/<letter>/` (lowercase, no /mnt prefix) or
fall back to `execute_code` + `open()`.

## Other WSL2-specific quirks to remember

1. **`workdir` parameter** to `terminal()` accepts only pure-ASCII
   paths (`/tmp`, `/home/user`, etc.). Any CJK character in the
   workdir string triggers:
   `Blocked: workdir contains disallowed character '金'.`
   This is the runner guard, not bash.

2. **Default CWD injection**: every new bash invocation prepends
   `cd "<session cwd>" &&` as line 1. If that line fails, the
   rest of the script (line 2) never runs — bash exits 126.
   - Even with `workdir=/tmp`, the runner *may* still inject
     `cd "<original CWD>"` first depending on version. If you see
     `bash: line 1: cd: <CJK path>: No such file or directory`
     followed by `bash: line 2: ...` that succeeded, the first
     line is harmless noise — your command ran.
   - In WSL2 the hermes cache files
     `C:/Users/li527/.hermes/cache/terminal/hermes-snap-*.sh` and
     `hermes-cwd-*.txt` show up as "missing" in stderr. These are
     runner bookkeeping; ignore them.

3. **WSL2 has no `which` binary** in the default PATH. `type -p X`
   is the portable equivalent. For Python tooling questions, just
   `subprocess.run(["python3", "-c", "import X"])` directly.

## Confirmed working recovery for this user (2026-06-03)

After the diagnosis above returned drvfs mounts at `/mnt/<letter>/`,
the working combination was:

- **`terminal()` for reads/lists**: `workdir="/tmp"` + paths
  starting with `/mnt/e/`.
- **`write_file`/`read_file`**: impossible from tool surface
  (CJK workdir blocked). Use `execute_code` with `os.makedirs` /
  `os.walk` / stdlib `open()` directly.
- **Bulk operations** (e.g. mirroring a 91-dir tree): one
  `execute_code` call, Python loop, no shell roundtrip per file.

For a worked example of a 91-dir scaffold, see the
`reference-project-mirror-scaffold.py` script in `scripts/` of
this skill.
