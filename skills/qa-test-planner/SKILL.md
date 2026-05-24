---
name: qa-test-planner
description: Generate comprehensive test plans, manual test cases, regression test suites, and bug reports for QA engineers. Includes Figma MCP integration for design validation.
trigger: explicit
agents: CodeBuddy, Trae CN
---

# QA Test Planner

A comprehensive skill for QA engineers to create test plans, generate manual test cases, build regression test suites, validate designs against Figma, and document bugs effectively.

> **Activation:** This skill is triggered only when explicitly called by name (e.g., `/qa-test-planner`, `qa-test-planner`, or `use the skill qa-test-planner`).

---

## Quick Start

**Create a test plan:**
```
"Create a test plan for the user authentication feature"
```

**Generate test cases:**
```
"Generate manual test cases for the checkout flow"
```

**Build regression suite:**
```
"Build a regression test suite for the payment module"
```

**Validate against Figma:**
```
"Compare the login page against the Figma design at [URL]"
```

**Create bug report:**
```
"Create a bug report for the form validation issue"
```

---

## Quick Reference

| Task | What You Get | Time |
|------|--------------|------|
| Test Plan | Strategy, scope, schedule, risks | 10-15 min |
| Test Cases | Step-by-step instructions, expected results | 5-10 min each |
| Regression Suite | Smoke tests, critical paths, execution order | 15-20 min |
| Figma Validation | Design-implementation comparison, discrepancy list | 10-15 min |
| Bug Report | Reproducible steps, environment, evidence | 5 min |
| TC Coverage Check | Coverage report, discrepancy analysis | 10-15 min per requirement |

---

## How It Works

```
Your Request
    │
    ▼
┌─────────────────────────────────────────────────────┐
│ 1. ANALYZE                                          │
│    • Parse feature/requirement                      │
│    • Identify test types needed                     │
│    • Determine scope and priorities                 │
├─────────────────────────────────────────────────────┤
│ 2. GENERATE                                         │
│    • Create structured deliverables                 │
│    • Apply templates and best practices             │
│    • Include edge cases and variations              │
├─────────────────────────────────────────────────────┤
│ 3. VALIDATE                                         │
│    • Check completeness                             │
│    • Verify traceability                            │
│    • Ensure actionable steps                        │
└─────────────────────────────────────────────────────┘
    │
    ▼
QA Deliverable Ready
```

---

## Commands

### Interactive Scripts

| Script | Purpose | Usage |
|--------|---------|-------|
| `./scripts/generate_test_cases.sh` | Create test cases interactively | Step-by-step prompts |
| `./scripts/create_bug_report.sh` | Generate bug reports | Guided input collection |

### Natural Language

| Request | Output |
|---------|--------|
| "Create test plan for {feature}" | Complete test plan document |
| "Generate {N} test cases for {feature}" | Numbered test cases with steps |
| "Build smoke test suite" | Critical path tests |
| "Compare with Figma at {URL}" | Visual validation checklist |
| "Document bug: {description}" | Structured bug report |
| "Check test case coverage for {requirement}" | Coverage report with discrepancy analysis |

### KCOS 证券行业专用

| 请求 | 输出 |
|------|------|
| "生成KCOS测试用例" / "导出KCOS测试用例为Excel" | 按KCOS格式的Excel文件（Python生成） |
| "生成金证系统测试用例" | 符合金证标准的测试用例 |
| "导出证券行业测试用例Excel" | 含证券行业专用字段的Excel |
| "检查测试用例是否覆盖需求" / "验证测试用例准确性" | 覆盖度验证报告，列出遗漏和偏差 |

### Python Excel 操作

```bash
# 安装依赖
pip install openpyxl pandas

# 执行脚本
python generate_test_cases.py

# 读取Excel需求文档
python read_requirements.py
```

---

## Core Deliverables

### 1. Test Plans
- Test scope and objectives
- Testing approach and strategy
- Environment requirements
- Entry/exit criteria
- Risk assessment
- Timeline and milestones

### 2. Manual Test Cases
- Step-by-step instructions
- Expected vs actual results
- Preconditions and setup
- Test data requirements
- Priority and severity

### 3. Regression Suites
- Smoke tests (15-30 min)
- Full regression (2-4 hours)
- Targeted regression (30-60 min)
- Execution order and dependencies

### 4. Figma Validation
- Component-by-component comparison
- Spacing and typography checks
- Color and visual consistency
- Interactive state validation

### 5. Bug Reports
- Clear reproduction steps
- Environment details
- Evidence (screenshots, logs)
- Severity and priority

---

## Anti-Patterns

| Avoid | Why | Instead |
|-------|-----|---------|
| Vague test steps | Can't reproduce | Specific actions + expected results |
| Missing preconditions | Tests fail unexpectedly | Document all setup requirements |
| No test data | Tester blocked | Provide sample data or generation |
| Generic bug titles | Hard to track | Specific: "[Feature] issue when [action]" |
| Skip edge cases | Miss critical bugs | Include boundary values, nulls |

---

## Verification Checklist

**Test Plan:**
- [ ] Scope clearly defined (in/out)
- [ ] Entry/exit criteria specified
- [ ] Risks identified with mitigations
- [ ] Timeline realistic

**Test Cases:**
- [ ] Each step has expected result
- [ ] Preconditions documented
- [ ] Test data available
- [ ] Priority assigned

**Bug Reports:**
- [ ] Reproducible steps
- [ ] Environment documented
- [ ] Screenshots/evidence attached
- [ ] Severity/priority set

---

## 测试用例覆盖度与准确性检查

生成 KCOS 测试用例后，**必须**进行覆盖度和准确性检查，确保测试用例与需求文档完全一致。

### 检查流程

```
生成测试用例
    │
    ▼
读取需求文档完整内容
    │
    ├── 关联需求编号
    ├── 主题/标题
    ├── 描述/需求分析
    ├── 升级内容（需求详细描述）
    ├── 字典项/枚举值
    └── 业务逻辑说明
    │
    ▼
逐条对比分析
    │
    ├── 测试用例 ↔ 需求功能点
    ├── 操作步骤 ↔ 需求描述
    ├── 预期结果 ↔ 验收标准
    └── 边界值 ↔ 业务规则
    │
    ▼
输出验证报告
    │
    ├── ✅ 覆盖完整
    ├── ❌ 存在遗漏
    ├── ⚠️ 存在偏差
    └── 🔴 完全错误
```

### 常见偏差类型

| 偏差类型 | 说明 | 示例 |
|----------|------|------|
| **字典错误** | 枚举值/状态码与需求文档不一致 | 状态码 1 应为"运行"，误写为"已发单" |
| **逻辑遗漏** | 遗漏了需求的特殊场景 | 只测试了终止清仓，未测试单纯卖出信号 |
| **条件缺失** | 遗漏了前提条件 | 清仓需区分"当天卖完"和"未卖完" |
| **状态遗漏** | 遗漏了状态流转 | 未测试"清仓中→已撤销"的流转 |
| **边界模糊** | 边界值定义不准确 | 5位小数未明确第6位是"拒绝"还是"截断" |

### 准确性验证表格

生成测试用例后，按以下表格逐条核对：

| 序号 | 需求编号 | 需求描述 | 测试用例 | 覆盖情况 | 问题/备注 |
|------|----------|----------|----------|----------|-----------|
| 1 | ZQKCOS-7546 | 佣金只允许输入小数位后5位 | 验证佣金5位小数正常 | ✅ 覆盖 | - |
| 2 | ZQKCOS-7546 | 限制输入第6位小数 | 验证佣金6位小数被拒绝 | ✅ 覆盖 | - |
| 3 | ZQKCOS-7509 | 状态字典 | 9个状态翻译用例 | ❌ **字典错误** | 状态1应为"运行" |
| 4 | ZQKCOS-7507 | 终止清仓后不再接收信号 | 验证不再接收新信号 | ✅ 覆盖 | - |
| 5 | ZQKCOS-7507 | 单纯卖出信号继续运行 | - | ❌ **遗漏** | 需补充该场景 |

### 验证检查清单

生成 KCOS 测试用例后，必须检查：

**1. 字典/枚举值验证**
- [ ] 读取需求文档中的所有枚举值/字典项
- [ ] 核对测试用例中的状态/类型与文档一致
- [ ] 检查说明/备注是否完整（如状态8的"清仓完成后进入5"）

**2. 业务逻辑完整性**
- [ ] 主流程是否覆盖
- [ ] 分支流程是否覆盖（如终止清仓 vs 单纯卖出）
- [ ] 状态流转是否覆盖（如 8→5）
- [ ] 边界条件是否覆盖

**3. 字段取值准确性**
- [ ] 目录层级 = 关联需求编号
- [ ] 作者 = 测试人员
- [ ] 前置条件/操作步骤/预期结果均带编号
- [ ] 编号从1开始，每条独立一行

### 修正示例

**修正前（错误）**：
```
用例: 验证状态1翻译为【已发单】
预期结果: 状态码1正确翻译为已发单
```

**修正后（正确）**：
```
用例: 验证跟单状态码1正确翻译为【运行】
预期结果: 状态码1正确翻译为【运行】
```

### 输出验证报告

检查完成后，输出以下格式的报告：

```
## 验证报告

### 需求1: ZQKCOS-XXXX ✅ 覆盖完整
| 用例 | 需求覆盖 | 状态 |
|------|----------|------|
| xxx | xxx | ✅ 正确 |

### 需求2: ZQKCOS-XXXX ❌ 存在偏差
| 用例 | 当前 | 应为 |
|------|------|------|
| xxx | xxx | xxx |

### 需求3: ZQKCOS-XXXX ⚠️ 遗漏
| 遗漏场景 | 补充用例 |
|----------|----------|
| xxx | 已补充 |
```

---

## References

- [Test Case Templates](references/test_case_templates.md) - Standard formats for all test types
- [Bug Report Templates](references/bug_report_templates.md) - Documentation templates
- [Regression Testing Guide](references/regression_testing.md) - Suite building and execution
- [Figma Validation Guide](references/figma_validation.md) - Design-implementation validation
- [Securities Test Templates](references/securities_test_templates.md) - **金融证券行业专用模板（金证KCOS系统）**
- [Python Excel Guide](references/python_excel_guide.md) - **Python 处理 Excel 指南（含 KCOS/SES 接口映射表 zipfile 读取代码）**
- [KCOS↔SES Adapter Mapping](references/kcos_ses_adapter_mapping.md) - **KCOS↔SES 适配器接口映射表解析**（入参+出参双向映射、字典转换规则、分支路由）
- [KCOS Excel Export Guide](#kcos-证券行业测试用例导出) - KCOS格式Excel导出规范

---

<details>
<summary><strong>Deep Dive: Test Case Structure</strong></summary>

### Standard Test Case Format

```markdown
## TC-001: [Test Case Title]

**Priority:** High | Medium | Low
**Type:** Functional | UI | Integration | Regression
**Status:** Not Run | Pass | Fail | Blocked

### Objective
[What are we testing and why]

### Preconditions
- [Setup requirement 1]
- [Setup requirement 2]
- [Test data needed]

### Test Steps
1. [Action to perform]
   **Expected:** [What should happen]

2. [Action to perform]
   **Expected:** [What should happen]

3. [Action to perform]
   **Expected:** [What should happen]

### Test Data
- Input: [Test data values]
- User: [Test account details]
- Configuration: [Environment settings]

### Post-conditions
- [System state after test]
- [Cleanup required]

### Notes
- [Edge cases to consider]
- [Related test cases]
- [Known issues]
```

### Test Types

| Type | Focus | Example |
|------|-------|---------|
| Functional | Business logic | Login with valid credentials |
| UI/Visual | Appearance, layout | Button matches Figma design |
| Integration | Component interaction | API returns data to frontend |
| Regression | Existing functionality | Previous features still work |
| Performance | Speed, load handling | Page loads under 3 seconds |
| Security | Vulnerabilities | SQL injection prevented |

</details>

<details>
<summary><strong>Deep Dive: Test Plan Template</strong></summary>

### Test Plan Structure

```markdown
# Test Plan: [Feature/Release Name]

## Executive Summary
- Feature/product being tested
- Testing objectives
- Key risks
- Timeline overview

## Test Scope

**In Scope:**
- Features to be tested
- Test types (functional, UI, performance)
- Platforms and environments
- User flows and scenarios

**Out of Scope:**
- Features not being tested
- Known limitations
- Third-party integrations (if applicable)

## Test Strategy

**Test Types:**
- Manual testing
- Exploratory testing
- Regression testing
- Integration testing
- User acceptance testing

**Test Approach:**
- Black box testing
- Positive and negative testing
- Boundary value analysis
- Equivalence partitioning

## Test Environment
- Operating systems
- Browsers and versions
- Devices (mobile, tablet, desktop)
- Test data requirements
- Backend/API environments

## Entry Criteria
- [ ] Requirements documented
- [ ] Designs finalized
- [ ] Test environment ready
- [ ] Test data prepared
- [ ] Build deployed

## Exit Criteria
- [ ] All high-priority test cases executed
- [ ] 90%+ test case pass rate
- [ ] All critical bugs fixed
- [ ] No open high-severity bugs
- [ ] Regression suite passed

## Risk Assessment

| Risk | Probability | Impact | Mitigation |
|------|-------------|--------|------------|
| [Risk 1] | H/M/L | H/M/L | [Mitigation] |

## Test Deliverables
- Test plan document
- Test cases
- Test execution reports
- Bug reports
- Test summary report
```

</details>

<details>
<summary><strong>Deep Dive: Bug Reporting</strong></summary>

### Bug Report Template

```markdown
# BUG-[ID]: [Clear, specific title]

**Severity:** Critical | High | Medium | Low
**Priority:** P0 | P1 | P2 | P3
**Type:** Functional | UI | Performance | Security
**Status:** Open | In Progress | Fixed | Closed

## Environment
- **OS:** [Windows 11, macOS 14, etc.]
- **Browser:** [Chrome 120, Firefox 121, etc.]
- **Device:** [Desktop, iPhone 15, etc.]
- **Build:** [Version/commit]
- **URL:** [Page where bug occurs]

## Description
[Clear, concise description of the issue]

## Steps to Reproduce
1. [Specific step]
2. [Specific step]
3. [Specific step]

## Expected Behavior
[What should happen]

## Actual Behavior
[What actually happens]

## Visual Evidence
- Screenshot: [attached]
- Video: [link if applicable]
- Console errors: [paste errors]

## Impact
- **User Impact:** [How many users affected]
- **Frequency:** [Always, Sometimes, Rarely]
- **Workaround:** [If one exists]

## Additional Context
- Related to: [Feature/ticket]
- Regression: [Yes/No]
- Figma design: [Link if UI bug]
```

### Severity Definitions

| Level | Criteria | Examples |
|-------|----------|----------|
| **Critical (P0)** | System crash, data loss, security | Payment fails, login broken |
| **High (P1)** | Major feature broken, no workaround | Search not working |
| **Medium (P2)** | Feature partial, workaround exists | Filter missing one option |
| **Low (P3)** | Cosmetic, rare edge cases | Typo, minor alignment |

</details>

<details>
<summary><strong>Deep Dive: Figma MCP Integration</strong></summary>

### Design Validation Workflow

**Prerequisites:**
- Figma MCP server configured
- Access to Figma design files
- Figma URLs for components/pages

**Process:**

1. **Get Design Specs from Figma**
```
"Get the button specifications from Figma file [URL]"

Response includes:
- Dimensions (width, height)
- Colors (background, text, border)
- Typography (font, size, weight)
- Spacing (padding, margin)
- Border radius
- States (default, hover, active, disabled)
```

2. **Compare Implementation**
```
TC: Primary Button Visual Validation
1. Inspect primary button in browser dev tools
2. Compare against Figma specs:
   - Dimensions: 120x40px
   - Border-radius: 8px
   - Background color: #0066FF
   - Font: 16px Medium #FFFFFF
3. Document discrepancies
```

3. **Create Bug if Mismatch**
```
BUG: Primary button color doesn't match design
Severity: Medium
Expected (Figma): #0066FF
Actual (Implementation): #0052CC
Screenshot: [attached]
Figma link: [specific component]
```

### What to Validate

| Element | What to Check | Tool |
|---------|---------------|------|
| Colors | Hex values exact | Browser color picker |
| Spacing | Padding/margin px | DevTools computed styles |
| Typography | Font, size, weight | DevTools font panel |
| Layout | Width, height, position | DevTools box model |
| States | Hover, active, focus | Manual interaction |
| Responsive | Breakpoint behavior | DevTools device mode |

### Example Queries
```
"Get button specifications from Figma design [URL]"
"Compare navigation menu implementation against Figma design"
"Extract spacing values for dashboard layout from Figma"
"List all color tokens used in Figma design system"
```

</details>

<details>
<summary><strong>Deep Dive: Regression Testing</strong></summary>

### Suite Structure

| Suite Type | Duration | Frequency | Coverage |
|------------|----------|-----------|----------|
| Smoke | 15-30 min | Daily | Critical paths only |
| Targeted | 30-60 min | Per change | Affected areas |
| Full | 2-4 hours | Weekly/Release | Comprehensive |
| Sanity | 10-15 min | After hotfix | Quick validation |

### Building a Regression Suite

**Step 1: Identify Critical Paths**
- What can users NOT live without?
- What generates revenue?
- What handles sensitive data?
- What's used most frequently?

**Step 2: Prioritize Test Cases**

| Priority | Description | Must Run |
|----------|-------------|----------|
| P0 | Business-critical, security | Always |
| P1 | Major features, common flows | Weekly+ |
| P2 | Minor features, edge cases | Releases |

**Step 3: Execution Order**
1. Smoke first - if fails, stop and fix build
2. P0 tests next - must pass before proceeding
3. P1 then P2 - track all failures
4. Exploratory - find unexpected issues

### Pass/Fail Criteria

**PASS:**
- All P0 tests pass
- 90%+ P1 tests pass
- No critical bugs open

**FAIL (Block Release):**
- Any P0 test fails
- Critical bug discovered
- Security vulnerability
- Data loss scenario

**CONDITIONAL:**
- P1 failures with workarounds
- Known issues documented
- Fix plan in place

</details>

<details>
<summary><strong>Deep Dive: Test Execution Tracking</strong></summary>

### Test Run Report Template

```markdown
# Test Run: [Release Version]

**Date:** 2024-01-15
**Build:** v2.5.0-rc1
**Tester:** [Name]
**Environment:** Staging

## Summary
- Total Test Cases: 150
- Executed: 145
- Passed: 130
- Failed: 10
- Blocked: 5
- Not Run: 5
- Pass Rate: 90%

## Test Cases by Priority

| Priority | Total | Pass | Fail | Blocked |
|----------|-------|------|------|---------|
| P0 (Critical) | 25 | 23 | 2 | 0 |
| P1 (High) | 50 | 45 | 3 | 2 |
| P2 (Medium) | 50 | 45 | 3 | 2 |
| P3 (Low) | 25 | 17 | 2 | 1 |

## Critical Failures
- TC-045: Payment processing fails
  - Bug: BUG-234
  - Status: Open

## Blocked Tests
- TC-112: Dashboard widget (API endpoint down)

## Risks
- 2 critical bugs blocking release
- Payment integration needs attention

## Next Steps
- Retest after BUG-234 fix
- Complete remaining 5 test cases
- Run full regression before sign-off
```

### Coverage Tracking

```markdown
## Coverage Matrix

| Feature | Requirements | Test Cases | Status | Gaps |
|---------|--------------|------------|--------|------|
| Login | 8 | 12 | Complete | None |
| Checkout | 15 | 10 | Partial | Payment errors |
| Dashboard | 12 | 15 | Complete | None |
```

</details>

<details>
<summary><strong>QA Process Workflow</strong></summary>

### Phase 1: Planning
- [ ] Review requirements and designs
- [ ] Create test plan
- [ ] Identify test scenarios
- [ ] Estimate effort and timeline
- [ ] Set up test environment

### Phase 2: Test Design
- [ ] Write test cases
- [ ] Review test cases with team
- [ ] Prepare test data
- [ ] Build regression suite
- [ ] Get Figma design access

### Phase 3: Execution
- [ ] Execute test cases
- [ ] Log bugs with clear steps
- [ ] Validate against Figma (UI tests)
- [ ] Track test progress
- [ ] Communicate blockers

### Phase 4: Reporting
- [ ] Compile test results
- [ ] Analyze coverage
- [ ] Document risks
- [ ] Provide go/no-go recommendation
- [ ] Archive test artifacts

</details>

<details>
<summary><strong>Best Practices</strong></summary>

### Test Case Writing

**DO:**
- Be specific and unambiguous
- Include expected results for each step
- Test one thing per test case
- Use consistent naming conventions
- Keep test cases maintainable

**DON'T:**
- Assume knowledge
- Make test cases too long
- Skip preconditions
- Forget edge cases
- Leave expected results vague

### Bug Reporting

**DO:**
- Provide clear reproduction steps
- Include screenshots/videos
- Specify exact environment details
- Describe impact on users
- Link to Figma for UI bugs

**DON'T:**
- Report without reproduction steps
- Use vague descriptions
- Skip environment details
- Forget to assign priority
- Duplicate existing bugs

### Regression Testing

**DO:**
- Automate repetitive tests when possible
- Maintain regression suite regularly
- Prioritize critical paths
- Run smoke tests frequently
- Update suite after each release

**DON'T:**
- Skip regression before releases
- Let suite become outdated
- Test everything every time
- Ignore failed regression tests

</details>

---

## Excel 文件处理规范（重要）

### 优先使用 Python

处理 Excel 文件时，**强烈建议使用 Python**，而非 PowerShell。原因：
- ✅ Python `openpyxl` 原生支持 UTF-8，无中文乱码问题
- ❌ PowerShell 处理中文时存在编码转换问题（GBK/UTF-8/BOM 敏感）
- ✅ Python 代码更简洁，跨平台兼容性好

### Python Excel 操作流程

```
1. 安装依赖
   pip install openpyxl pandas

2. 读取 Excel
   from openpyxl import load_workbook
   wb = load_workbook('input.xlsx')
   ws = wb.active
   # 读取单元格
   value = ws['A1'].value

3. 生成 Excel
   from openpyxl import Workbook
   wb = Workbook()
   ws = wb.active
   ws['A1'] = '表头'
   wb.save('output.xlsx')

4. 执行脚本
   python generate_test_cases.py
```

### Windows PowerShell 中文处理问题

如果必须使用 PowerShell，请注意：

| 问题 | 原因 | 解决方案 |
|------|------|----------|
| 中文变成乱码 | 文件编码不一致 | 使用 `-Encoding UTF8` |
| 路径中文字符错误 | COM 对象编码问题 | 先复制到临时目录 |
| 字符串解析错误 | PowerShell 解析器问题 | 避免在脚本中使用中文字符串 |

**不推荐的方式：**
```powershell
# ❌ 会导致中文乱码
$Excel.Workbooks.Open("C:\中文路径\文件.xlsx")

# ❌ 字符串中的中文会被错误解析
$Sheet.Cells.Item(1,1) = "用例名称"  # 报错
```

**推荐的方式：**
```powershell
# ✅ 先复制文件到临时目录
Copy-Item "C:\中文路径\文件.xlsx" "$env:TEMP\file.xlsx"

# ✅ 使用 Python 处理（推荐）
python generate_test_cases.py
```

---

## KCOS 证券行业测试用例导出

### 适用场景

当用户需求涉及以下关键词时，自动使用 KCOS 格式导出 Excel：
- KCOS、金证、证券、ZQKCOS、策略商城、条件单
- 金融系统、交易系统、券商

### KCOS Excel 字段规范

| 字段名 | 必填 | 说明 | 示例 | 取值来源 |
|--------|------|------|------|----------|
| 目录层级 | 是 | 模块分类，支持多级 | 策略商城管理/产品管理 | **取自需求文档"关联需求编号"字段** |
| 用例名称 | 是 | 格式：验证[功能点][预期结果] | 验证收费方式列表分页显示正常 | 根据需求内容生成 |
| 用例类型 | 是 | 自动化用例/非自动化用例 | 非自动化用例 | 固定值 |
| 关联需求编号 | 是 | JIRA 编号 | ZQKCOS-7454 | 取自需求文档"关联需求编号"字段 |
| 作者 | 是 | 用例编写人 | 李海云 | **取自需求文档"测试人员"字段** |
| 步骤名 | 是 | 步骤标识 | 步骤一 | 固定值 |
| 前置条件 | 是 | 测试执行前条件 | 1. 已登录系统 2. 有操作权限 | 根据需求分析生成 |
| 执行步骤 | 是 | 详细操作步骤 | 1. 进入收费方式管理页面 | 根据需求分析生成 |
| 预期结果 | 是 | 期望系统响应 | 页面正常加载，显示收费方式列表 | 根据需求分析生成 |
| 描述 | 否 | 补充说明 | 边界值测试 | 可选 |

### 字段取值映射规则

生成 KCOS 测试用例时，按以下规则映射需求文档字段：

| Excel 字段 | 取自需求文档字段 |
|------------|------------------|
| **目录层级** | 关联需求编号（如 ZQKCOS-7546、ZQKCOS-7509） |
| **作者** | 测试人员 |
| **关联需求编号** | 关联需求编号 |

### 需求文档字段参考

以《KCOS金证交易服务中台系统需求列表导出文档》为例：

| 需求文档列名 | Excel 字段映射 | 说明 |
|--------------|----------------|------|
| 关联需求编号 | 目录层级、关联需求编号 | 例：ZQKCOS-7546 |
| 主题/标题 | 用例名称（参考） | 需求的简要描述 |
| 描述 | 补充参考 | 需求详细说明 |
| 创建人 | 参考 | 需求的创建者 |
| **测试人员** | **作者** | 用例编写人 |
| 优先级 | 优先级（参考） | P0/P1/P2/P3 |

### 测试用例内容格式规范（必须遵守）

生成测试用例时，**前置条件**、**操作步骤**、**预期结果**三部分必须全部带编号，格式要求如下：

#### 格式示例

```
前置条件：
1. 已登录系统
2. 具有产品管理权限
3. 进入【策略商城管理】-【产品管理】页面
4. 找到可编辑的产品记录

操作步骤：
1. 点击【编辑】按钮进入产品编辑页面
2. 找到佣金输入框
3. 输入佣金值：0.12345（5位小数）
4. 点击【保存】按钮

预期结果：
1. 佣金字段正常接受5位小数输入
2. 保存成功，无错误提示
3. 页面显示保存成功提示
```

#### 格式要求

| 部分 | 格式要求 | 示例 |
|------|----------|------|
| 前置条件 | 每条单独一行，以 `1.` `2.` `3.` 开头 | `1. 已登录系统` |
| 操作步骤 | 每步单独一行，以 `1.` `2.` `3.` 开头 | `1. 点击【提交】按钮` |
| 预期结果 | 每条单独一行，以 `1.` `2.` `3.` 开头 | `1. 显示提交成功提示` |

#### 注意事项

- ✅ 每条内容必须独立成行
- ✅ 编号必须从 1 开始，连续编号
- ✅ 编号与内容之间有空格
- ✅ 内容简洁明确，避免长句
- ✅ 操作步骤与预期结果一一对应
- ❌ 禁止使用无编号的列表格式
- ❌ 禁止将多条内容合并为一行

#### Python 生成示例

```python
# 正确格式
前置条件 = "1. 已登录系统\n2. 进入产品管理页面\n3. 存在待编辑产品"
操作步骤 = "1. 点击编辑按钮\n2. 修改佣金为5位小数\n3. 点击保存"
预期结果 = "1. 保存成功\n2. 显示保存成功提示"

# 错误格式（禁止）
前置条件 = "1. 已登录系统，有产品管理权限，进入产品管理页面"
操作步骤 = "1. 点击编辑，修改佣金，点击保存"
```

### 用例编号规则

```
格式: TC-{系统}-{模块}-{序号}

示例:
- TC-WEB-PROD-001    (WEB端-产品管理-001)
- TC-APP-USER-005    (APP端-用户管理-005)
- TC-API-PAY-012     (API接口-支付模块-012)
```

### 优先级定义

| 优先级 | 定义 | 执行要求 |
|--------|------|----------|
| P0 | 核心功能，阻塞性问题 | 必须100%通过 |
| P1 | 主要功能，影响用户体验 | 必须90%以上通过 |
| P2 | 次要功能，有替代方案 | 建议通过 |
| P3 | 优化类，不影响主流程 | 可选执行 |

### 用例名称规范

```
格式: 验证[功能点/操作][预期结果/系统响应]

正确示例:
✓ 验证收费方式列表分页显示正常
✓ 验证新增收费方式成功后提示正确
✓ 验证删除已关联产品的收费方式时系统阻止并提示

错误示例:
✗ 测试收费方式功能
✗ 收费方式管理测试
✗ 检查bug修复情况
```

### Excel 导出流程

```
用户请求
    │
    ▼
检测 KCOS/证券/金证关键词 ──否──→ 使用标准格式
    │是
    ▼
确认关联需求编号和作者
    │
    ▼
生成测试用例内容
    │
    ▼
按KCOS字段映射组织数据
    │
    ▼
    │
    ▼
使用 Python (openpyxl) 生成 Excel 文件
    │
    ▼
    │
导出为 .xlsx 文件
```

> ⚠️ **重要提示**: 导出 Excel 时请使用 Python (`openpyxl`)，避免使用 PowerShell。
> PowerShell 处理中文时存在编码问题，可能导致乱码。
> 详见 [Python Excel Guide](references/python_excel_guide.md)

### 示例 KCOS 测试用例

| 目录层级 | 用例名称 | 用例类型 | 关联需求编号 | 作者 | 步骤名 | 前置条件 | 执行步骤 | 预期结果 | 描述 |
|----------|----------|----------|----------|--------|------|--------|----------|----------|----------|--------|
| 策略商城管理/产品管理 | 验证收费方式列表分页显示正常 | 非自动化用例 | ZQKCOS-7454 | 李海云 | 步骤一 | 1.已登录系统 2.有产品管理权限 | 1.进入【策略商城管理】-【产品管理】<br>2.点击【收费方式管理】 | 1.页面正常加载<br>2.显示收费方式列表<br>3.分页控件正常显示 | 需求描述 |

---

## Examples

<details>
<summary><strong>Example: Login Flow Test Case</strong></summary>

```markdown
## TC-LOGIN-001: Valid User Login

**Priority:** P0 (Critical)
**Type:** Functional
**Estimated Time:** 2 minutes

### Objective
Verify users can successfully login with valid credentials

### Preconditions
- User account exists (test@example.com / Test123!)
- User is not already logged in
- Browser cookies cleared

### Test Steps
1. Navigate to https://app.example.com/login
   **Expected:** Login page displays with email and password fields

2. Enter email: test@example.com
   **Expected:** Email field accepts input

3. Enter password: Test123!
   **Expected:** Password field shows masked characters

4. Click "Login" button
   **Expected:**
   - Loading indicator appears
   - User redirected to /dashboard
   - Welcome message shown: "Welcome back, Test User"
   - Avatar/profile image displayed in header

### Post-conditions
- User session created
- Auth token stored
- Analytics event logged

### Edge Cases to Consider
- TC-LOGIN-002: Invalid password
- TC-LOGIN-003: Non-existent email
- TC-LOGIN-004: SQL injection attempt
- TC-LOGIN-005: Very long password
```

</details>

<details>
<summary><strong>Example: Responsive Design Test Case</strong></summary>

```markdown
## TC-UI-045: Mobile Navigation Menu

**Priority:** P1 (High)
**Type:** UI/Responsive
**Devices:** Mobile (iPhone, Android)

### Objective
Verify navigation menu works correctly on mobile devices

### Preconditions
- Access from mobile device or responsive mode
- Viewport width: 375px (iPhone SE) to 428px (iPhone Pro Max)

### Test Steps
1. Open homepage on mobile device
   **Expected:** Hamburger menu icon visible (top-right)

2. Tap hamburger icon
   **Expected:**
   - Menu slides in from right
   - Overlay appears over content
   - Close (X) button visible

3. Tap menu item
   **Expected:** Navigate to section, menu closes

4. Compare against Figma mobile design [link]
   **Expected:**
   - Menu width: 280px
   - Slide animation: 300ms ease-out
   - Overlay opacity: 0.5, color #000000
   - Font size: 16px, line-height 24px

### Breakpoints to Test
- 375px (iPhone SE)
- 390px (iPhone 14)
- 428px (iPhone 14 Pro Max)
- 360px (Galaxy S21)
```

</details>

---

**"Testing shows the presence, not the absence of bugs." - Edsger Dijkstra**

**"Quality is not an act, it is a habit." - Aristotle**
