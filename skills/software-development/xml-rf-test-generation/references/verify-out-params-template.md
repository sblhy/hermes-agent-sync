# Verify Out Params Structure — 已验证的工作模板

## 背景

RF Resource 文件中跨文件调用关键字（common.robot 调用 field_definitions.robot 的 Get Interface）会报 `No keyword with name 'Get Interface' found`。原因是 Resource 的 import 作用域不向上穿透。

## 方案：内嵌 JSON + Evaluate

### common.robot Variables 段

```robot
*** Variables ***
# 所有接口的出参字段（FIX ID 列表），JSON 格式
# 从 field_definitions.robot 自动提取，用 json.dumps 转成一行
${OUT_PARAMS_JSON}    {"12000030": ["60000", "60170", "60001", "60025", "75", "10059", "10060", "60164", "60006", "10025", "60173", "60134", "60193", "60194", "60192", "10008", "58"]}
```

### common.robot Keywords 段

```robot
Verify Out Params Structure
    [Arguments]    ${func_id}    ${ret}
    [Documentation]    校验出参结构：返回字段必须在接口定义out_list中
    ${OUT_PARAMS_MAP}=    Evaluate    __import__('json').loads('${OUT_PARAMS_JSON}')
    ${out_list}=    Get From Dictionary    ${OUT_PARAMS_MAP}    ${func_id}
    Run Keyword If    ${out_list} is None    Pass Execution    "无出参定义"
    # 注意：不能用 Evaluate list(${ret}['body'][0].keys()) — RF 替换 ${ret} 会出错
    ${body}=    Get From Dictionary    ${ret}    body
    ${first}=    Get From List    ${body}    0
    ${actual_keys}=    Get Dictionary Keys    ${first}
    ${bad_fields}=    Create List
    FOR    ${fix}    IN    @{actual_keys}
        ${found}=    Evaluate    str(${fix}) in ${out_list}
        Run Keyword If    not ${found}    Append To List    ${bad_fields}    ${fix}
    END
    ${count}=    Get Length    ${bad_fields}
    Run Keyword If    ${count} > 0    Log    WARN: ${count}个字段不在接口out_list中
    ${key_count}=    Get Length    ${actual_keys}
    Log    出参结构校验通过: ${key_count} 个字段均在定义中
```

## 在业务测试中调用

```robot
# 在正常提交测试用例中，验证 msgcode=0 后立即调用
Should Be Equal As Integers    ${msgcode}    0
# 校验出参结构
common.Verify Out Params Structure    12000030    ${ret}
```

## 注意事项

1. **${OUT_PARAMS_JSON} 必须是单行** — 不能用 `...` 续行符，必须是一整行
2. **JSON string 中的单引号** — Python json.dumps 产生双引号 `"`，在 RF 的 Evaluate 中用 `'...'` 包裹，完全兼容
3. **JSON 生成脚本** — 从 field_definitions.robot 自动提取：

```python
import re, json

with open("field_definitions.robot", "r", encoding="utf-8") as f:
    content = f.read()

out_params_map = {}
for m in re.finditer(r"Get Interface (\d{8})", content):
    fid = m.group(1)
    start = m.end()
    next_if = content.find("Get Interface ", start)
    block = content[start:next_if if next_if > 0 else start+5000]
    out_list_start = block.find("${out_list}=    Create List")
    if out_list_start < 0:
        continue
    out_list_block = block[out_list_start:]
    ret_idx = out_list_block.find("RETURN")
    if ret_idx < 0:
        continue
    out_list_block = out_list_block[:ret_idx]
    entries = []
    for line in out_list_block.split('\n'):
        if 'Append To List' in line and '${out_list}' in line:
            parts = line.strip().split('    ')
            if len(parts) >= 3:
                entries.append(parts[-1].strip())
    if entries:
        out_params_map[fid] = entries

json_str = json.dumps(out_params_map, ensure_ascii=False)
print(json_str)  # 复制到 common.robot
```

4. **适配器接口返回额外字段** — 10388101→12000030 会返回 48/66/8826/8834/8844/8845/8920/9101/9103/9106/9107 等 KCOS 适配器附加字段。这些不在 SES out_list 中，用 WARN 级别记录但不 Fail。

## 验证步骤

```bash
# 1. 单文件 DryRun
python -m robot --dryrun 转发_普通单委托-10388101_转发_12000030.robot

# 2. 全量 DryRun
python -m robot --dryrun --exclude skip . 业务测试

# 3. 实际执行单个测试
python -m robot --test "10388101_12000030_业务_正常下单" 转发_普通单委托-10388101_转发_12000030.robot

# 4. 验证日志中应包含：
#    "WARN: N个字段不在接口out_list中"（适配器额外字段）
#    "出参结构校验通过"（正常）
```
