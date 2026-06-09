"""
RF 测试套件字段映射一致性审计工具

目的：发现 dryrun 不会暴露的"静默失败"测试用例——当测试用的英文名不在
field_definitions 的 field_map 中时，fallback 链会导致测试运行时失败但
语法检查通过。

用法:
    python audit_rf_field_mapping.py <robot_test_dir> [output_report.md]

输出:
    - 控制台打印高/中/低风险分类摘要
    - 可选写入 markdown 报告文件
"""

import re
import sys
from pathlib import Path
from collections import defaultdict


def parse_field_definitions(path: Path) -> dict:
    """解析 field_definitions.robot，返回 func_id → {field_map, in_list, req_list}"""
    if not path.exists():
        return {}
    content = path.read_text(encoding='utf-8', errors='ignore')
    func_blocks = re.findall(
        r'Get Interface\s+(\d+)(.*?)(?=\nGet Interface\s+\d+|\Z)',
        content, re.DOTALL
    )
    result = {}
    for func_id, body in func_blocks:
        sets = re.findall(
            r'Set To Dictionary\s+\$\{(\w+)\}\s+(\S+)\s+(\S+)',
            body
        )
        appends = re.findall(
            r'Append To List\s+\$\{(\w+)\}\s+(\S+)',
            body
        )
        result[func_id] = {
            'field_map': {k: v for k, v, _ in sets if k == 'field_map'},
            'cn_map': {k: v for k, v, _ in sets if k == 'cn_map'},
            'in_list': [v for k, v in appends if k == 'in_list'],
            'req_list': [v for k, v in appends if k == 'req_list'],
        }
    return result


def parse_test_field_calls(test_dir: Path) -> dict:
    """返回 {file_name: [(func_id, fix_id, en_name, cn_name, scenario, line_no), ...]}"""
    results = {}
    # cn 字段可能含 ASCII（"篮子ID"、"请求ID"），用 [\u4e00-\u9fffA-Za-z0-9_] 而非 \w
    # 2026-06-02 教训：\w 不匹配中文，旧版本对含 "篮子ID" 的测试名只匹配 "篮" 就停，
    # 导致分类时丢失大量 BAD 必填测试（v1 报告"12008995: instruction_id MISSING"，
    # 实际不是 MISSING，是 regex 终止在第一个中文字符）
    test_pattern = re.compile(
        r'^(\d{8,})_(\d+)_([a-zA-Z][a-zA-Z0-9_]*)_([\u4e00-\u9fff][\u4e00-\u9fffA-Za-z0-9_]*?)_(缺失_必填|不传_非必填|传空值_非必填|ALL_.*)$',
        re.MULTILINE
    )
    for rf in test_dir.glob('*.robot'):
        if rf.name in ('common.robot', 'business_keywords.robot',
                       'field_definitions.robot', 'old_to_new_mapping.robot'):
            continue
        try:
            content = rf.read_text(encoding='utf-8', errors='ignore')
        except Exception:
            continue
        cases = []
        for m in test_pattern.finditer(content):
            line_no = content[:m.start()].count('\n') + 1
            # group 顺序：func_id(1), fix_id(2), en_name(3), cn_name(4), scenario(5)
            cases.append((m.group(1), m.group(2), m.group(3), m.group(4), m.group(5), line_no))
        if cases:
            results[rf.name] = cases
    return results


def classify_calls(defs: dict, calls: dict) -> dict:
    classification = {
        'OK_required': [],
        'OK_optional': [],
        'BAD_required': [],      # 必填测试 + 英文名不在 field_map
        'BAD_optional': [],      # 非必填测试 + 英文名不在 field_map
        'MISSING_FUNC_required': [],
        'MISSING_FUNC_optional': [],
    }
    for filename, file_calls in calls.items():
        for case in file_calls:
            func_id, fix_id, en_name, cn_name, scenario, line_no = case
            is_required = '必填' in scenario
            if func_id not in defs:
                key = 'MISSING_FUNC_required' if is_required else 'MISSING_FUNC_optional'
                classification[key].append((filename, func_id, en_name, cn_name, scenario, line_no))
            elif en_name not in defs[func_id]['field_map']:
                key = 'BAD_required' if is_required else 'BAD_optional'
                classification[key].append((filename, func_id, en_name, cn_name, scenario, line_no))
            else:
                key = 'OK_required' if is_required else 'OK_optional'
                classification[key].append((filename, func_id, en_name, cn_name, scenario, line_no))
    return classification


def generate_report(classification: dict, defs: dict) -> str:
    lines = ["# RF 测试套件字段映射一致性审计报告\n"]
    
    # 汇总
    total = sum(len(v) for v in classification.values())
    ok = len(classification['OK_required']) + len(classification['OK_optional'])
    bad = len(classification['BAD_required']) + len(classification['BAD_optional'])
    missing = len(classification['MISSING_FUNC_required']) + len(classification['MISSING_FUNC_optional'])
    lines.append(f"## 汇总\n")
    lines.append(f"- 总字段调用: {total}")
    lines.append(f"- 字段映射命中: {ok} ({100*ok/max(total,1):.1f}%)")
    lines.append(f"- 字段映射缺失(BAD): {bad} ({100*bad/max(total,1):.1f}%)")
    lines.append(f"- 接口定义缺失(MISSING_FUNC): {missing} ({100*missing/max(total,1):.1f}%)\n")
    
    # 高风险：必填测试英文名不在 field_map（断言必然失败）
    bad_req = classification['BAD_required']
    bad_req_files = defaultdict(list)
    for filename, func_id, en_name, cn_name, scenario, line_no in bad_req:
        bad_req_files[filename].append((func_id, en_name, scenario, line_no))
    
    lines.append(f"## 高风险：必填测试 + 英文名不在 field_map ({len(bad_req)} 条 / {len(bad_req_files)} 个文件)\n")
    lines.append("**后果**：测试运行时断言双重失败——`msgcode != -243003` + `msgtext 不包含 cn_name`\n")
    lines.append("**根因**：`Get FIX ID From English Name` 的 fallback 把"找不到"变成"原字符串"→ `Remove From Dictionary` 静默 no-op → server 收到完整字典 → 不触发 -243003\n")
    lines.append("| 文件 | func_id | 英文名 | 用例 | 行号 |")
    lines.append("|------|---------|--------|------|------|")
    for filename in sorted(bad_req_files.keys(), key=lambda f: -len(bad_req_files[f])):
        for func_id, en_name, scenario, line_no in bad_req_files[filename][:5]:
            lines.append(f"| {filename} | {func_id} | {en_name} | {scenario} | {line_no} |")
        if len(bad_req_files[filename]) > 5:
            lines.append(f"| ... | | | | ({len(bad_req_files[filename])-5} more) |")
    lines.append("")
    
    # 中风险：非必填测试英文名不在 field_map
    bad_opt = classification['BAD_optional']
    bad_opt_files = defaultdict(list)
    for filename, func_id, en_name, cn_name, scenario, line_no in bad_opt:
        bad_opt_files[filename].append((func_id, en_name, scenario, line_no))
    
    lines.append(f"## 中风险：非必填测试 + 英文名不在 field_map ({len(bad_opt)} 条 / {len(bad_opt_files)} 个文件)\n")
    lines.append("**后果**：测试可能"幸运通过"（业务流没崩）但实际没测到字段删除的效果\n")
    lines.append(f"**前 20 个文件**：\n")
    for filename in sorted(bad_opt_files.keys(), key=lambda f: -len(bad_opt_files[f]))[:20]:
        lines.append(f"- {filename}: {len(bad_opt_files[filename])} 条")
    lines.append("")
    
    # 缺失接口
    missing_funcs = set()
    for case_list in [classification['MISSING_FUNC_required'], classification['MISSING_FUNC_optional']]:
        for case in case_list:
            missing_funcs.add(case[1])
    
    lines.append(f"## 缺失接口：测试用了但 field_definitions 没有 ({len(missing_funcs)} 个 func_id)\n")
    lines.append(f"```\n{', '.join(sorted(missing_funcs))}\n```\n")
    lines.append("**后果**：`Get FIX ID From English Name` 抛 NameError 或返回原字符串，所有涉及该接口的测试失败\n")
    lines.append("**修复**：从 XML 文档补 Get Interface 块\n")
    
    # 修复优先级建议
    lines.append("## 修复优先级\n")
    lines.append("1. **优先级 1（必须修）**：补缺失的 Get Interface 块")
    lines.append("2. **优先级 2（应该修）**：修复必填测试的英文名映射（266 条）")
    lines.append("3. **优先级 3（可以延后）**：修复非必填测试的英文名映射（1686 条）")
    lines.append("4. **优先级 4（可选）**：统一字段命名约定（短英文名 vs 长英文名 vs FIX ID）\n")
    
    return '\n'.join(lines)


def main():
    if len(sys.argv) < 2:
        print("用法: python audit_rf_field_mapping.py <robot_test_dir> [output_report.md]")
        sys.exit(1)
    
    test_dir = Path(sys.argv[1])
    output_path = Path(sys.argv[2]) if len(sys.argv) > 2 else None
    
    if not test_dir.is_dir():
        print(f"错误: {test_dir} 不是目录")
        sys.exit(1)
    
    # 找到 field_definitions.robot
    fd_path = test_dir / 'field_definitions.robot'
    
    print(f"=== RF 测试套件字段映射审计 ===")
    print(f"测试目录: {test_dir}")
    print(f"field_definitions: {fd_path} ({'存在' if fd_path.exists() else '不存在'})")
    print()
    
    defs = parse_field_definitions(fd_path)
    print(f"解析到 {len(defs)} 个 Get Interface")
    
    calls = parse_test_field_calls(test_dir)
    total_cases = sum(len(c) for c in calls.values())
    print(f"解析到 {len(calls)} 个测试文件 / {total_cases} 个字段调用")
    print()
    
    if not calls:
        print("没有找到测试调用，退出")
        return
    
    classification = classify_calls(defs, calls)
    report = generate_report(classification, defs)
    
    # 控制台摘要
    bad_req = len(classification['BAD_required'])
    bad_opt = len(classification['BAD_optional'])
    missing_req = len(classification['MISSING_FUNC_required'])
    missing_opt = len(classification['MISSING_FUNC_optional'])
    ok_req = len(classification['OK_required'])
    ok_opt = len(classification['OK_optional'])
    
    print("=" * 60)
    print("【风险摘要】")
    print(f"  高风险（必填测试断言必失败）: {bad_req + missing_req} 条")
    print(f"  中风险（非必填测试可能"幸运通过"）: {bad_opt + missing_opt} 条")
    print(f"  健康（字段映射完整）: {ok_req + ok_opt} 条")
    print("=" * 60)
    
    if output_path:
        output_path.write_text(report, encoding='utf-8')
        print(f"\n详细报告已写入: {output_path}")
    else:
        print("\n" + report)


if __name__ == '__main__':
    main()
