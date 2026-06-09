#!/usr/bin/env python3
"""Mirror a reference directory's directory tree into a target,
creating a README.md placeholder in every subdirectory.

Use case: "scaffold a new project folder based on the structure of
an existing one." The user runs this from `execute_code` so CJK
paths work; the tool runner's bash-injection problem never enters
the picture.

Adapted from a real session (2026-06-03) where the user asked to
mirror `E:\金证上海总部\策略执行` into
`E:\金证上海总部\中金财富新策略执行平台` and got 91 subdirectories
plus 67 README files in a single `execute_code` call.

Usage:
    exec(open(r"path/to/reference_mirror.py").read())
    or just paste the body into an execute_code call.
"""

import os
from typing import Iterable, Set

# Default placeholder template for every new README.md.
# Tweak per project; the placeholder describes intent, not boilerplate.
DEFAULT_README = """# {dirname}

> 目录占位:由 reference_mirror 脚本生成。
> 项目根:{root}
> 参考位置:{reference}
> 实际归档说明待补。
"""

# Top-level subdirectories that are tool/VCS state and should NOT be
# mirrored. Edit per project.
DEFAULT_EXCLUDE = (".svn", ".git", ".claude", "node_modules", "__pycache__",
                   "workspace", "GTU", "JYBPU", "malbmtest")


def walk_dirs(root: str, exclude: Iterable[str] = ()) -> Set[str]:
    """Return the set of directory paths (relative to root, using '/')
    found under `root`, minus any whose path contains a segment in
    `exclude`.
    """
    out: Set[str] = set()
    for r, dirs, files in os.walk(root):
        rel = os.path.relpath(r, root)
        if rel == ".":
            rel = ""
        parts = [p for p in rel.split(os.sep) if p]
        if any(p in exclude for p in parts):
            continue
        out.add(rel.replace(os.sep, "/"))
    return out


def mirror_scaffold(
    reference_root: str,
    target_root: str,
    readme_template: str = DEFAULT_README,
    exclude: Iterable[str] = DEFAULT_EXCLUDE,
    skip_existing: bool = True,
    verbose: bool = True,
) -> dict:
    """Create `target_root` and replicate `reference_root`'s subdir
    tree, dropping a README.md in each subdirectory.

    Returns a summary dict with keys: created, readmes_written, skipped.
    Does not delete or overwrite existing files when `skip_existing=True`.
    """
    os.makedirs(target_root, exist_ok=True)
    ref = walk_dirs(reference_root, exclude)
    created: list = []
    readmes: list = []
    skipped: list = []

    # Build all subdirectories under target.
    for rel in sorted(ref):
        if not rel:
            continue  # skip root, just ensure it exists
        target_sub = os.path.join(target_root, rel)
        if not os.path.isdir(target_sub):
            os.makedirs(target_sub, exist_ok=True)
            created.append(target_sub)
        # README.md in every subdir.
        readme_path = os.path.join(target_sub, "README.md")
        if os.path.exists(readme_path) and skip_existing:
            skipped.append(readme_path)
            continue
        body = readme_template.format(
            dirname=os.path.basename(target_sub) or target_sub,
            root=target_root,
            reference=os.path.join(reference_root, rel),
        )
        with open(readme_path, "w", encoding="utf-8") as f:
            f.write(body)
        readmes.append(readme_path)

    summary = {
        "created": created,
        "readmes_written": readmes,
        "skipped": skipped,
    }
    if verbose:
        print(f"reference dirs found: {len(ref)}")
        print(f"target subdirs created: {len(created)}")
        print(f"READMEs written: {len(readmes)}")
        print(f"READMEs skipped (already exist): {len(skipped)}")
    return summary


# Example invocation, edit paths and run from `execute_code`:
#
#   mirror_scaffold(
#       r"E:\\金证上海总部\\策略执行",
#       r"E:\\金证上海总部\\中金财富新策略执行平台",
#   )
