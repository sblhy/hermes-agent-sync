# check_fixid.robot `${FIELD_NAMES}` 修复 — 2026-05-21

## 问题
全量测试时发现 1 个 FAIL：
```
Evaluating expression 'json.loads($FIELD_NAMES).get("12000001", {})' failed: Variable '$FIELD_NAMES' not found.
```

## 根因
`common.robot` 重建后，`${FIELD_NAMES}` 已从 Variables 区块删除。但 `check_fixid.robot` 仍直接引用 `${FIELD_NAMES}`：

```robot
${mapping}=    Evaluate    json.loads($FIELD_NAMES).get("12000001", {})
${inner}=    Evaluate    $mapping.get("cl_strategy_no", {})
```

## 修复
将 `check_fixid.robot` 改为使用 `Get FIX ID From English Name`：

```robot
*** Test Cases ***
Verify FIX ID lookup
    ${fix_id}=    Get FIX ID From English Name    12000001    cl_strategy_no
    Log    cl_strategy_no fix_id=[${fix_id}]
    Should Be Equal As Strings    ${fix_id}    60000
```

## 教训
对 `common.robot` 做全局修改后，必须搜索**所有** `.robot` 文件中的相关引用，不能只检查 `common.robot` 和 `business_keywords.robot`。
