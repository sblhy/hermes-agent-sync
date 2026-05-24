# Verify robot file indentation and write integrity
#
# Rules (May 2026):
#   Test case .robot files: keyword body = 4 spaces
#   Resource/keyword-definition .robot files (common.robot, business_keywords.robot):
#       keyword body = TAB characters (user-confirmed, RIDE-compatible)
#   Settings section: 0 spaces / 0 tabs

import os

def verify_robot_file(path, is_resource_file=False):
    """Verify robot file: indent check + size confirmation.

    Args:
        path: Path to the .robot file
        is_resource_file: If True, keyword bodies must use Tab indent (not spaces).
                          If False (test .robot), keyword bodies must use 4-space indent.
    """
    with open(path, "rb") as f:
        raw = f.read()

    lines = raw.split(b"\r\n")
    size = len(raw)

    errors = []
    in_kw = False
    for i, line in enumerate(lines):
        stripped = line.lstrip(b" \t")
        if not stripped or stripped.startswith(b"***"):
            in_kw = False
            continue
        leading = len(line) - len(stripped)
        if leading == 0 and stripped:
            in_kw = True
        elif in_kw and leading > 0:
            if is_resource_file:
                # Resource files: Tab required
                if stripped[0:1] != b"\t":
                    errors.append(f"Line {i+1}: expected Tab, got [{leading}] {repr(stripped[:40])}")
            else:
                # Test .robot files: 4-space required
                if leading != 4:
                    errors.append(f"Line {i+1}: expected 4 spaces, got [{leading}] {repr(stripped[:40])}")

    return {"size": size, "errors": errors, "error_count": len(errors)}


def verify_all_robot_files(dir_path):
    """Verify all .robot files in a directory.

    Auto-detects resource files by name: common.robot and business_keywords.robot
    are treated as resource files (Tab indent). All others are treated as test files
    (4-space indent).
    """
    results = {}
    resource_names = {"common.robot", "business_keywords.robot"}
    for fname in sorted(os.listdir(dir_path)):
        if fname.endswith(".robot"):
            fpath = os.path.join(dir_path, fname)
            is_res = fname in resource_names
            results[fname] = verify_robot_file(fpath, is_resource_file=is_res)
    return results
