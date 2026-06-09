"""
RF 测试套件 ename alias 注入工具

用途：审计发现 BAD_required（必填测试英文名不在已有 Get Interface 块的
      field_map 中）时，用本工具批量注入 en→fixid 别名到对应块。

依赖：仅 Python 3.6+ 标准库。

用法：
    python fill_missing_ename_aliases.py <test_dir> <field_definitions.robot> [--dry-run]

工作原理：
    1. 解析测试文件，提取 (funcid, ename, fixid, cn_name) 四元组
    2. 解析 field_definitions 中已有 Get Interface 块
    3. 对每个块，注入 ename→fixid 的 Set To Dictionary 行
    4. 注入前先备份目标文件

与 generate_get_interface_from_tests.py 的区别：
    - 本工具：补已有块（block 存在但 field_map 不全）
    - 生成工具：创建新块（block 不存在）
    - 审计完成后先跑本工具，再跑生成工具

真实案例：2026-06-02 中金财富 RF 套件注入 1171 个 ename alias。
"""

import argparse
import os
import re
import sys
from datetime import datetime
from pathlib import Path


# cn 字段可能含 ASCII（"篮子ID"、"请求ID"），用 [\u4e00-\u9fffA-Za-z0-9_] 而非 [\u4e00-\u9fff]
# 2026-06-02 教训：v1 用 [\u4e00-\u9fff]+? 对"篮子ID"只匹配"篮"就停，后续字段全错位
CN_PATTERN = r'[\u4e00-\u9fff][\u4e00-\u9fffA-Za-z0-9_]*?'


def parse_test_field_meta(test_dir: Path) -> dict:
    """从所有测试文件提取 (funcid, ename) -> (fixid, cn_name)"""
    result = {}
    test_pattern = re.compile(
        rf'^(\d{{8,}})_(\d+)_([a-zA-Z][a-zA-Z0-9_]*)_({CN_PATTERN})_(?:缺失|不传|传空值)',
        re.MULTILINE
    )

    for rf in sorted(test_dir.glob('*.robot')):
        if rf.name in ('common.robot', 'business_keywords.robot',
                       'field_definitions.robot', 'old_to_new_mapping.robot'):
            continue
        try:
            content = rf.read_text(encoding='utf-8')
        except UnicodeDecodeError:
            content = rf.read_text(encoding='gb2312', errors='ignore')

        if '必填' not in content and '非必填' not in content:
            continue

        for m in test_pattern.finditer(content):
            funcid = m.group(1)
            fixid = m.group(2)
            en = m.group(3)
            cn = m.group(4)
            result[(funcid, en)] = (fixid, cn)

    return result


def parse_existing_blocks(defs_content: str) -> dict:
    """解析已有 Get Interface 块，返回 funcid -> {field_map_keys, block_start, block_end, return_pos}

    block_start: 'Get Interface X' 行的起始位置
    block_end: RETURN 行的结束位置
    return_pos: RETURN 行的起始位置（用于插入前定位）
    """
    result = {}

    # 用宽容的 RETURN pattern：支持 \t+RETURN（1~4 个 tab）
    # 2026-06-02 教训：KCOS 适配器 block 用 \t\t\t\tRETURN
    pattern = re.compile(
        r'^(Get Interface\s+(\d+)\n)(.*?)(\n\t+RETURN[^\n]*)',
        re.MULTILINE | re.DOTALL
    )

    for m in pattern.finditer(defs_content):
        funcid = m.group(2)
        body = m.group(3)
        return_line = m.group(4)

        # 提取已有 field_map keys
        field_keys = set()
        for sm in re.finditer(r'Set To Dictionary\s+\$\{field_map\}\s+(\S+)\s+(\S+)', body):
            k, v = sm.group(1), sm.group(2)
            # 排除 fixid self-map
            if not (k.isdigit() and v.isdigit() and k == v):
                field_keys.add(k)

        # 定位 RETURN 行的换行符位置（用于在 RETURN 前插入）
        return_pos_in_match = m.start(4)
        result[funcid] = {
            'field_map_keys': field_keys,
            'block_start': m.start(),
            'block_end': m.end(),
            'return_newline_pos': return_pos_in_match,  # \n 在 RETURN 前的位置
        }

    return result


def generate_alias_insertions(entries: list) -> str:
    """生成 alias 插入代码（在 RETURN 前）"""
    lines = []
    for en, fixid, cn in entries:
        lines.append(f"\t# {cn} [in](auto-mapped by test ename)")
        lines.append(f"\tSet To Dictionary    ${{field_map}}    {en}    {fixid}")
    return "\n".join(lines)


def main():
    ap = argparse.ArgumentParser(description='RF 测试套件 ename alias 注入工具')
    ap.add_argument('test_dir', help='robot_tests_win 目录路径')
    ap.add_argument('defs_file', help='field_definitions.robot 路径')
    ap.add_argument('--dry-run', action='store_true', help='只打印计划，不修改文件')
    args = ap.parse_args()

    test_dir = Path(args.test_dir)
    defs_file = Path(args.defs_file)

    if not test_dir.exists():
        print(f"ERROR: 测试目录不存在: {test_dir}", file=sys.stderr)
        sys.exit(1)
    if not defs_file.exists():
        print(f"ERROR: field_definitions 不存在: {defs_file}", file=sys.stderr)
        sys.exit(1)

    # 1. 提取测试用到的 (funcid, ename) -> (fixid, cn)
    print(f"[INFO] 扫描测试目录: {test_dir}")
    test_meta = parse_test_field_meta(test_dir)
    print(f"[INFO] 提取 {len(test_meta)} 个 (funcid, ename) 元数据")

    # 2. 解析已有 Get Interface 块
    defs_content = defs_file.read_text(encoding='utf-8')
    blocks = parse_existing_blocks(defs_content)
    print(f"[INFO] 解析到 {len(blocks)} 个 Get Interface 块")

    # 3. 按 funcid 分组，计算每个块需要注入的 alias
    by_fid = {}
    for (fid, en), (fixid, cn) in test_meta.items():
        by_fid.setdefault(fid, []).append((en, fixid, cn))

    plan = {}  # fid -> list of (en, fixid, cn) to insert
    for fid, entries in by_fid.items():
        if fid not in blocks:
            continue  # 块不存在，由 generate_get_interface_from_tests.py 处理
        existing_keys = blocks[fid]['field_map_keys']
        # 关键不变量：只检查 en not in existing_field_map
        # 不检查 fixid in cn_map（cn_map 里有 fixid 不代表 en 已收录）
        missing = [(en, fixid, cn) for en, fixid, cn in entries if en not in existing_keys]
        if missing:
            # 去重（按 en）
            seen = set()
            uniq = []
            for en, fixid, cn in missing:
                if en not in seen:
                    seen.add(en)
                    uniq.append((en, fixid, cn))
            plan[fid] = uniq

    total_inserts = sum(len(v) for v in plan.values())
    print(f"\n[PLAN] 需要注入 {total_inserts} 个 alias 到 {len(plan)} 个块")

    if total_inserts == 0:
        print("[DONE] 无需注入")
        return

    if args.dry_run:
        print("\n" + "=" * 60)
        print("DRY RUN — 注入计划（不修改文件）：")
        print("=" * 60)
        for fid, entries in sorted(plan.items(), key=lambda x: -len(x[1]))[:5]:
            print(f"\nGet Interface {fid}: 注入 {len(entries)} 个 alias")
            for en, fixid, cn in entries[:3]:
                print(f"  {en} -> {fixid} ({cn})")
            if len(entries) > 3:
                print(f"  ... +{len(entries)-3} more")
        return

    # 4. 执行注入（从后往前改，避免位置偏移）
    backup_path = defs_file.parent / f"{defs_file.name}.bak.{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    backup_path.write_bytes(defs_file.read_bytes())
    print(f"[INFO] 已备份: {backup_path}")

    # 重新解析（防止与上一次修改冲突）
    defs_content = defs_file.read_text(encoding='utf-8')
    blocks = parse_existing_blocks(defs_content)

    insertions = []  # (insert_pos, text)
    for fid, entries in plan.items():
        if fid not in blocks:
            print(f"[WARN] 块 {fid} 已不存在（可能被前次注入处理过），跳过")
            continue
        block = blocks[fid]
        # 在 RETURN 行的 \n 前插入
        insert_pos = block['return_newline_pos']
        text = "\n" + generate_alias_insertions(entries)
        insertions.append((insert_pos, text))

    # 按位置倒序（从后往前改）
    insertions.sort(key=lambda x: -x[0])
    for pos, text in insertions:
        defs_content = defs_content[:pos] + text + defs_content[pos:]

    # 5. 写文件
    defs_file.write_text(defs_content, encoding='utf-8')
    print(f"[INFO] 注入完成，新文件大小: {defs_file.stat().st_size} bytes")
    print(f"\n[DONE] 下一步：")
    print(f"  1. python scripts/audit_rf_field_mapping.py {test_dir}")
    print(f"  2. python -m robot --dryrun {defs_file.parent}")


if __name__ == '__main__':
    main()
