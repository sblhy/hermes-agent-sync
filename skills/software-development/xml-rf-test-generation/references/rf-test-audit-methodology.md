# RF 测试套件结构化审计方法论

**目的**：在 robot --dryrun 之后、实跑之前，发现那些**会在运行时静默失败**的测试用例。dryrun 只检查语法和关键字存在性，不检查字段映射完整性。

**核心洞察（2026-06-01）**：82.5% 的字段调用（1952/2366）的字段名既不在 field_map 也不在 in_list 中，但 dryrun 仍 PASS——因为 fallback 链把"找不到"静默地转化成了"传完整字典"。实跑才会报 -243003 失败。

## 何时运行此审计

- 完成一轮 XML→RF 测试生成之后、提交 PR 之前
- 接口定义文档发生变更后（KS4_SES_xxx_YYYYMMDD.xml 有 diff）
- 测试套件"看起来一切正常"但实跑失败率突然升高时
- 接手别人维护的 RF 测试项目时（首轮发现隐藏问题）

## 关键陷阱：fallback 链让 dryrun 失明

`common.robot` 中三个关键字的 fallback 行为导致 silent failure：

```robot
# 1) 找不到字段时直接返回原字符串作为 FIX ID
Get FIX ID From English Name    ${func_id}    ${field_name}
    ${res}=    Run Keyword    Get Interface    ${func_id}
    ${field_map}=    Set Variable    ${res}[0]
    ${fix_id}=    Get From Dictionary    ${field_map}    ${field_name}
    # 上面这一行若 ${field_name} 不在 field_map，会抛 KeyError
    # 修复版本：捕获 KeyError 并 RETURN 原字符串作为"看起来像 FIX ID"的兜底
```

```robot
# 2) 找不到时返回原字符串（2026-05-29 加的 fallback）
获取字段中文名    ${func_id}    ${field_name}
    # ... 同样有 fallback 逻辑
```

```robot
# 3) Get All Base Params 遍历 in_list
Get All Base Params    ${func_id}
    ${res}=    Get Interface    ${func_id}
    ${field_map}=    Set Variable    ${res}[0]
    ${in_list}=    Set Variable    ${res}[3]
    # 关键：遍历的是 in_list（FIX ID 数字），不是测试中使用的英文名
    # 测试中传 "ORDER_QTY"，但 field_map 中只存了 {38: 38}（KCOS 模式）
    # → Get FIX ID From English Name 返回 "ORDER_QTY"（fallback 字符串）
    # → 这个 fallback 字符串不是数字 FIX ID
    # → unfixpram[48] = placeholder 仍然正常生成
    # → 测试运行时 server 收到完整字典，不触发 -243003
    # → 测试 "失败" 不是因为 -243003，而是因为 "ORDER_QTY" 不在中文 msgtext 中
```

## 失败链路详解（必填字段缺失测试）

测试用例：
```robot
${fid}_${fix}_${en}_${cn}_缺失_必填
    [Documentation]    【必填】{cn} 缺失 -> -243003
    必填字段缺失    ${fid}    ${en}
```

调用 `必填字段缺失` 关键字（common.robot）：
```robot
必填字段缺失    [Arguments]    ${func_id}    ${field_name}
    ${biz}=    Get All Base Params    ${func_id}        # 完整 unfixpram
    # 关键：尝试"删除" field_name 对应的字段
    # 但 Dictionary Remove From Dictionary 找不到 key 时是 silent no-op
    Remove From Dictionary    ${biz}    ${field_name}    # 静默失败！
    ${ret}=    Call Api By Func Id With Remove    ${func_id}    ${biz}    ${field_name}
    # 上面这一步再 Remove 一次（也静默失败）
    # server 收到的字典包含所有必填字段 → msgcode=0 或 -243003 的真实原因
    Should Be Equal As Integers    ${ret}[msgcode}    -243003    # 实际不一定是 -243003
    Should Contain    ${ret}[msgtext}    ${cn_name}    # cn_name 可能是英文 "ORDER_QTY"
```

**双重失败**：
1. 断言 `msgcode == -243003` 失败（实际可能是 0 或其他错误码）
2. 断言 `msgtext 包含 cn_name` 失败（cn_name 是英文"ORDER_QTY"，server 中文消息是"功能入参[委托数量]不能为空"）

## 审计方法论（4 步）

### Step 1: 解析 field_definitions

```python
import re
from pathlib import Path

def parse_field_definitions(path: Path) -> dict:
    """解析 field_definitions.robot，返回 func_id → {field_map, in_list, req_list}"""
    content = path.read_text(encoding='utf-8')
    # 提取每个 Get Interface 块
    func_blocks = re.findall(
        r'Get Interface\s+(\d+)(.*?)(?=\nGet Interface\s+\d+|^\*\*\* Keywords)',
        content, re.MULTILINE | re.DOTALL
    )
    result = {}
    for func_id, body in func_blocks:
        # 提取 Set To Dictionary
        sets = re.findall(
            r'Set To Dictionary\s+\$\{(\w+)\}\s+(\S+)\s+(\S+)',
            body
        )
        # 提取 Append To List
        appends = re.findall(
            r'Append To List\s+\$(\w+)\}\s+(\S+)',
            body
        )
        result[func_id] = {
            'field_map': {k: v for k, v, _ in sets if k == 'field_map'},
            'in_list': [v for k, v in appends if k == 'in_list'],
            'req_list': [v for k, v in appends if k == 'req_list'],
        }
    return result
```

### Step 2: 解析测试文件中的字段调用

```python
def parse_test_field_calls(test_dir: Path) -> dict:
    """返回 {file_name: [(func_id, field_name, is_required), ...]}"""
    results = {}
    for rf in test_dir.glob('*.robot'):
        content = rf.read_text(encoding='utf-8')
        # 匹配测试用例名格式：{fid}_{fix}_{en}_{cn}_{scenario}
        # 例：12000001_60000_OP_USER_OPE_缺失_必填
        cases = re.findall(
            r'^(\d{8,})_(\d+)_(\w+)_(\w+?)_(缺失_必填|不传_非必填|传空值_非必填)',
            content, re.MULTILINE
        )
        results[rf.name] = cases
    return results
```

### Step 3: 分类映射问题

```python
def classify_calls(defs: dict, calls: dict) -> dict:
    """对每个测试调用分类：
    - OK: 英文名在 field_map 中
    - BAD: 英文名不在 field_map（fallback 路径）
    - MISSING_FUNC: func_id 不在 field_definitions 中
    """
    classification = {'OK': [], 'BAD': [], 'MISSING_FUNC': []}
    for filename, file_calls in calls.items():
        for func_id, fix_id, en_name, cn_name, scenario in file_calls:
            is_req = '必填' in scenario
            if func_id not in defs:
                classification['MISSING_FUNC'].append(
                    (filename, func_id, en_name, is_req)
                )
            elif en_name not in defs[func_id]['field_map']:
                classification['BAD'].append(
                    (filename, func_id, en_name, is_req)
                )
            else:
                classification['OK'].append(
                    (filename, func_id, en_name, is_req)
                )
    return classification
```

### Step 4: 按"风险"分类报告

```python
def report(classification: dict) -> str:
    lines = ["## RF 测试套件结构化审计报告\n"]
    
    # 高风险：必填字段缺失测试的英文名不在 field_map
    bad_required = [c for c in classification['BAD'] if c[3]]
    by_file = {}
    for filename, func_id, en_name, _ in bad_required:
        by_file.setdefault(filename, []).append((func_id, en_name))
    
    lines.append(f"### 高风险（必填测试，断言必然失败）: {len(bad_required)} 条 / {len(by_file)} 个文件")
    for f, calls in sorted(by_file.items(), key=lambda x: -len(x[1]))[:20]:
        lines.append(f"  {f}: {len(calls)} 条")
    
    # 中风险：非必填测试的英文名不在 field_map（可能"幸运通过"但测的不是真东西）
    bad_optional = [c for c in classification['BAD'] if not c[3]]
    lines.append(f"\n### 中风险（非必填测试，测的可能是空对象）: {len(bad_optional)} 条")
    
    # 缺失接口：测试用了 field_definitions 没有的 func_id
    missing_funcs = set(c[1] for c in classification['MISSING_FUNC'])
    lines.append(f"\n### 缺失接口（field_definitions 缺）: {len(missing_funcs)} 个")
    lines.append(f"  {sorted(missing_funcs)}")
    
    return '\n'.join(lines)
```

## 真实数据（2026-06-01 中金财富 RF 套件审计）

```
总测试文件: 113 个（109 业务 + 4 支撑）
总测试用例: 2495 个
字段调用总数: 2366 个
分类:
  OK (field_map 命中):         414 个 (17.5%)
  BAD (field_map 未命中):      1952 个 (82.5%)  ← 静默失败
  MISSING_FUNC:                 45 个

按必填/非必填细分 BAD:
  必填缺失测试:   266 个（断言必然失败）涉及 55 个文件
  非必填测试:    1686 个（可能"幸运通过"但无意义）涉及 67 个文件
  ALL_必填测试:   45 个（field_definitions 缺整个 func_id）
```

## 三类问题的根因与修复

### 类别 1: Get Interface 缺失（45 个测试）

**根因**：field_definitions.robot 中没有某个 func_id 的 Get Interface 块，导致 `Get FIX ID From English Name ${fid}` 抛 NameError（如果没 fallback）或返回原字符串。

**修复**：从 XML 文档补 Get Interface 块，或在 field_definitions 中加 fallback 返回空字典。

**优先级**：高（实跑直接报错或返回错误结果）

### 类别 2: 必填测试英文名不在 field_map（266 个）

**根因**：
- 字段命名约定不一致：测试用长英文名（`order_qty`），field_definitions 用短英文名（`qty`）或 FIX ID（`38`）
- 短英文名冲突：多个字段都叫 `id`/`code`/`type`/`board`/`market`/`acct`

**修复**：
- **方案 A**（推荐）：建立"长英文名 → 短英文名 → FIX ID"三层映射，field_definitions 加 alias 映射
- **方案 B**：在测试用例中改用 field_definitions 已有的英文名
- **方案 C**：修改 `Get FIX ID From English Name` 让 fallback 严格报错（不返回原字符串），迫使问题暴露

**优先级**：高（断言失败，CI 红）

### 类别 3: 非必填测试英文名不在 field_map（1686 个）

**根因**：同类别 2，但非必填测试 "删除字段" 后业务逻辑没有验证字段是否真的被删除（只是断言不报错），所以可能 "幸运通过"。

**修复**：同类别 2，**但优先级可低**——因为非必填测试主要验证"业务流不因为某字段不传而崩"，即使字段没真删掉，也能验证这一层。

**优先级**：中（应修但不影响 CI 红色）

## 字段命名约定的统一方向

**问题现状**：
- 55 个 Get Interface 的 in_list 用短英文名（`code`/`id`/`board`/`market`/`acct`）
- 16 个 Get Interface 的 in_list 用 FIX ID 数字
- 测试用例用长英文名（`trade_code`/`trade_board`/`order_market`）

**推荐方向**：
1. **field_definitions 内部统一用 FIX ID 数字**（最简单，无歧义）
2. 测试用例调用时改用 FIX ID：`必填字段缺失    10388101    38`
3. 删除英文名字段名中间层（彻底避免命名不一致）

**前提**：所有 Get Interface 都补充了完整的 FIX ID 映射。

## 与"派 DeepSeek 全量评审"的关系

此方法论 = **程序化、可重现、量化** 的审计，适合发现 80% 的字段映射问题。
DeepSeek 评审 = **人工细看代码风格、命名一致性、测试逻辑** 的审计，适合发现 20% 的语义/逻辑问题。

**两者互补**：
1. 先跑此方法论的脚本，发现数据完整性问题
2. 修复数据完整性问题后，再派 DeepSeek 做最后一遍代码风格评审
3. **不要颠倒顺序**——DeepSeek 评审发现"必填测试用了不存在的英文名"会浪费 token，应该先脚本筛掉

## 工具脚本

完整的审计脚本 `scripts/audit_rf_field_mapping.py` 可独立运行，输出 markdown 报告到当前目录的 `audit_report.md`。

## 参考

- 主 skill: `xml-rf-test-generation`
- 关联章节: SKILL.md 的"评审已生成的 RF 测试用例"和"生成端新陷阱"两节
- 真实案例: 2026-06-01 中金财富 RF 套件审计（中金上海总部/KSMP_SES_接口测试/robot_tests_win）
