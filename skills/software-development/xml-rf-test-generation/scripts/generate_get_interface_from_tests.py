"""
从 RF 测试用例名反向生成 Get Interface 关键字块。
用途：审计发现 MISSING_FUNC（field_definitions 缺某些 func_id）时，用本工具
      从测试文件本身提取字段元数据，自动补齐缺失的 Get Interface 块。

依赖：仅 Python 3.6+ 标准库。

用法：
    python generate_get_interface_from_tests.py <test_dir> <field_definitions.robot> [--dry-run]

    --dry-run: 只打印生成的代码，不写文件

工作原理：
    测试用例名格式：<funcid>_<fixid>_<en>_<cn>_<action>[(<必填|非必填>)]
      例：12000001_60000_broker_id_经纪商编号_缺失_必填
      例：12000034_15_currency_币种_不传_非必填
    提取 (funcid, fixid, en, cn, is_required) 五元组 → 生成符合 schema 的 Get Interface 块。

生成策略（与现有 71 个块保持一致）：
    - in_list 收录 11 个固定入参 + 业务字段 en
    - field_map 双映射：en→fixid 和 fixid→fixid
    - cn_map 用 FIX ID 做 key
    - type_map 统一 VARCHAR(64)（无 XML 源时保守默认值）
    - req_list 收录必填字段 en

备份策略：
    写文件前自动备份目标文件到 <target>.bak.<timestamp>。

真实案例：2026-06-02 中金财富 RF 套件 25 个缺失 Get Interface 块自动补齐。
"""

import argparse
import os
import re
import sys
from datetime import datetime
from pathlib import Path


# 11 个固定入参 FIX ID（与 Get Common Params 关键字一致）
FIXED_PARAMS = [8810, 8811, 8812, 8813, 8814, 8815, 8816, 8821, 8823, 8826, 8920]


def parse_tests(content: str, funcid: str) -> dict:
    """从测试文件内容解析指定 funcid 的所有字段元数据。

    Returns:
        {fixid: (en, cn, is_required)}，fixid 首次出现优先
    """
    # 模式：{funcid}_{fix}_{en}_{cn}_{action}[_必填|_非必填]?
    #   en: 字母开头、字母数字下划线组成
    #   cn: 任意中文字符（非贪婪）
    #   action: 缺失 | 不传 | 传空值
    pattern = rf'{funcid}_(\d+)_([a-zA-Z][a-zA-Z0-9_]*)_([\u4e00-\u9fff]+?)_(?:缺失|不传|传空值)'

    result = {}
    for m in re.finditer(pattern, content):
        fixid = m.group(1)
        en = m.group(2)
        cn = m.group(3)

        # 必填判定：同行包含 "_必填"（"_不传" 描述动作，"_非必填" 描述属性）
        line_end = content.find('\n', m.start())
        if line_end == -1:
            line_end = len(content)
        line = content[m.start():line_end]
        is_required = '_必填' in line

        # 首次出现优先：缺失/不传/传空值 三种动作中第一个出现的判定
        if fixid not in result:
            result[fixid] = (en, cn, is_required)

    return result


def collect_fields_from_dir(test_dir: Path, target_funcids: list) -> dict:
    """从目录里所有 .robot 文件提取目标 funcid 的字段。

    Returns:
        {funcid: {fixid: (en, cn, is_required)}}，合并所有文件
    """
    all_fields = {}

    for rf_file in sorted(test_dir.glob('*.robot')):
        # 跳过支撑文件（无 funcid 命名前缀）
        fname = rf_file.name
        if fname.startswith(('common.', 'business_keywords.', 'field_definitions.',
                             'old_to_new_mapping.', 'init.')):
            continue
        if 'back' in fname.lower() or 'old' in fname.lower():
            continue

        try:
            content = rf_file.read_text(encoding='utf-8')
        except UnicodeDecodeError:
            content = rf_file.read_text(encoding='gb2312', errors='ignore')

        # 必须有必填/非必填关键字（否则不是测试文件）
        if '必填' not in content and '非必填' not in content:
            continue

        for fid in target_funcids:
            if not fname.startswith(fid + '_'):
                continue
            fields = parse_tests(content, fid)
            if fields:
                if fid not in all_fields:
                    all_fields[fid] = {}
                all_fields[fid].update(fields)
            break  # 每个文件只对应一个 funcid

    return all_fields


def generate_block(funcid: str, fields: dict) -> str:
    """生成单个 Get Interface 关键字块。"""
    lines = [f"Get Interface {funcid}"]
    lines += ["\t${field_map}=    Create Dictionary",
              "\t${cn_map}=    Create Dictionary",
              "\t${type_map}=    Create Dictionary",
              "\t${in_list}=    Create List",
              "\t${req_list}=    Create List"]

    # 11 个固定入参
    for fp in FIXED_PARAMS:
        lines.append(f"\tAppend To List    ${{in_list}}    {fp}")

    # 业务字段（按 fixid 数值排序）
    for fixid, (en, cn, is_req) in sorted(fields.items(), key=lambda x: int(x[0])):
        lines.append(f"\t# {cn} [in]{'(必填)' if is_req else ''}")
        # field_map 双映射
        lines.append(f"\tSet To Dictionary    ${{field_map}}    {en}    {fixid}")
        lines.append(f"\tSet To Dictionary    ${{field_map}}    {fixid}    {fixid}")
        # cn_map 用 FIX ID 做 key
        lines.append(f"\tSet To Dictionary    ${{cn_map}}    {fixid}    {cn}")
        # type_map 默认 VARCHAR(64)
        lines.append(f"\tSet To Dictionary    ${{type_map}}    {fixid}    VARCHAR(64)")
        # in_list 收录 en
        lines.append(f"\tAppend To List    ${{in_list}}    {en}")
        if is_req:
            lines.append(f"\tAppend To List    ${{req_list}}    {en}")

    lines.append(f"\tRETURN    ${{field_map}}    ${{cn_map}}    ${{type_map}}    ${{in_list}}    ${{req_list}}")
    return "\n".join(lines)


def generate_blocks(funcid_to_fields: dict) -> str:
    """生成所有缺失块的完整代码（含注释头）。"""
    output = [
        "",
        "# ============================================================",
        "# ===== Auto-generated Get Interface keywords (do not edit)",
        "# ===== Source: reverse-extracted from test case names <funcid>_<fixid>_<en>_<cn>_<scenario>",
        f"# ===== Generated at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
        "# ===== NOTE: 必填/非必填 标签来自测试用例后缀，未与接口 XML 文档交叉验证",
        "# ============================================================",
    ]

    for fid in sorted(funcid_to_fields.keys()):
        fields = funcid_to_fields[fid]
        output.append("")
        output.append(generate_block(fid, fields))

    return "\n".join(output) + "\n"


def detect_existing_funcids(defs_path: Path) -> set:
    """检测 field_definitions.robot 中已存在的 func_id。"""
    if not defs_path.exists():
        return set()
    content = defs_path.read_text(encoding='utf-8')
    return set(re.findall(r'^Get Interface\s+(\d+)', content, re.MULTILINE))


def detect_missing_funcids(test_dir: Path) -> set:
    """从测试文件检测使用但未在 field_definitions 中的 func_id。"""
    used = set()
    for rf in test_dir.glob('*.robot'):
        fname = rf.name
        if fname.startswith(('common.', 'business_keywords.', 'field_definitions.',
                             'old_to_new_mapping.', 'init.')):
            continue
        # 文件名以 funcid 开头
        m = re.match(r'(\d{8})_', fname)
        if m:
            used.add(m.group(1))
    return used


def backup_file(path: Path) -> Path:
    """备份目标文件，返回备份路径。"""
    ts = datetime.now().strftime('%Y%m%d_%H%M%S')
    backup = path.parent / f"{path.name}.bak.{ts}"
    backup.write_bytes(path.read_bytes())
    return backup


def main():
    ap = argparse.ArgumentParser(description='从 RF 测试名反向生成 Get Interface 块')
    ap.add_argument('test_dir', help='robot_tests_win 目录路径')
    ap.add_argument('defs_file', help='field_definitions.robot 路径')
    ap.add_argument('--funcids', nargs='*', help='指定要生成的 funcid 列表（默认：自动检测缺失）')
    ap.add_argument('--dry-run', action='store_true', help='只打印生成代码，不写文件')
    args = ap.parse_args()

    test_dir = Path(args.test_dir)
    defs_file = Path(args.defs_file)

    if not test_dir.exists():
        print(f"ERROR: 测试目录不存在: {test_dir}", file=sys.stderr)
        sys.exit(1)

    # 检测目标 funcid
    if args.funcids:
        target = set(args.funcids)
        print(f"[INFO] 用户指定 {len(target)} 个 func_id")
    else:
        used = detect_missing_funcids(test_dir)
        existing = detect_existing_funcids(defs_file)
        target = used - existing
        print(f"[INFO] 测试用 {len(used)} 个 func_id, 已存在 {len(used & existing)}, 缺失 {len(target)}")

    if not target:
        print("[INFO] 没有缺失的 Get Interface 块，无需生成")
        return

    # 提取字段
    print(f"[INFO] 从测试目录提取字段: {test_dir}")
    fields = collect_fields_from_dir(test_dir, sorted(target))

    if not fields:
        print("[WARN] 未提取到任何字段，请检查测试文件命名格式", file=sys.stderr)
        sys.exit(1)

    # 统计
    total_fields = sum(len(v) for v in fields.values())
    print(f"[INFO] 成功提取 {len(fields)}/{len(target)} 个 func_id，共 {total_fields} 个字段")
    missing = target - set(fields.keys())
    if missing:
        print(f"[WARN] 以下 funcid 未提取到字段（可能是空壳文件）: {sorted(missing)}")

    # 生成代码
    code = generate_blocks(fields)

    if args.dry_run:
        print("\n" + "=" * 60)
        print("DRY RUN — 以下代码将追加到 field_definitions.robot:")
        print("=" * 60)
        print(code)
        print("=" * 60)
        return

    # 写文件（先备份）
    if defs_file.exists():
        backup = backup_file(defs_file)
        print(f"[INFO] 已备份原文件: {backup}")

    with open(defs_file, 'a', encoding='utf-8') as f:
        f.write(code)

    new_size = defs_file.stat().st_size
    print(f"[INFO] 追加 {len(code)} 字符，新文件大小: {new_size} bytes")
    print(f"[INFO] 下一步：python -m robot --dryrun {defs_file.parent}")


if __name__ == '__main__':
    main()
