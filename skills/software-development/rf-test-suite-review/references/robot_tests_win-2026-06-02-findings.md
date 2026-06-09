# robot_tests_win 评审 — 2026-06-02

## 规模
- 113 .robot 文件，~2600 测试用例
- 支撑文件：common.robot(19KB), business_keywords.robot(12KB), field_definitions.robot(645KB), old_to_new_mapping.robot(16KB)

## 已修复

### 1. 转发文件 -243003 → 90001（7文件）
适配器(103xxxxx)对字段删除统一返回 90001，非 -243003。
修复文件：转发_启停接口, 转发_委托查询(x2), 转发_子委托查询, 转发_成交查询, 转发_普通单撤单, 转发_条件单委托
含 `[Documentation]` 注释同步修正。

### 2. old_to_new_mapping.robot 重复映射（38行）
6个映射段存在重复 `Set To Dictionary` 行。
采用 keep-LAST 策略。8991 有值冲突(60107→20348)，保留修正值 20348。
文件从 13459 → 11467 chars。

### 3. 转发_普通单委托 Keywords 缩进
Keywords 段使用4空格改为1Tab。

## 已知但未修复

### field_definitions.robot 结构性重复
96个 Get Interface 块各自独立定义固定入参字段(8810-8920系列)。
5147条 Set To Dictionary，仅1772条唯一。需系统重构。

### 骨架文件（6个）
12009003-12009006: KS4_SES XML 中为自闭合标签，无字段定义
12009504: 不存在于任何 XML
转发_普通单撤单: 仅1条用例

### DeepSeek 命名报告
35处大小写"不一致"可能为假阳性（新旧接口命名约定不同）。

## 假警报
- Create Server Dict 冲突: business_keywords.robot 只是调用（非定义）
