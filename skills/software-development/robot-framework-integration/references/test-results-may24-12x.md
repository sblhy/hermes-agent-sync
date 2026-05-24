# 测试结果 — 12开头接口 (2026-05-24)

## 执行汇总

| 批次 | 文件 | 测试 | 通过 | 失败 | 通过率 | XML大小 |
|------|------|------|------|------|--------|---------|
| results/ (38个文件, DEBUG→截断) | 38 | 977 | 977 | 0 | 100.0% | 162.8MB(截断) |
| results_rem/ (11个文件, INFO) | 11 | 511 | 426 | 85 | 83.4% | 56.8MB |
| **总计** | **49** | **1488** | **1403** | **85** | **94.3%** | |

## 失败根因

**85个失败 = 同一原因**：field_definitions.robot 中缺少 `Get Interface 12000020` 和 `Get Interface 12000021` 关键字。

| 错误信息 | 接口 | 失败数 |
|----------|------|--------|
| `No keyword with name 'Get Interface 12000020' found` | 12000020 外部普通单委托 | 69 |
| `No keyword with name 'Get Interface 12000021' found` | 12000021 外部普通单撤单 | 16 |

### 背景
- `12000020` 和 `12000021` 测试文件存在，但 field_definitions.robot 中无定义
- SES XML（KS4_SES_策略业务接口.xml）中也**不存在**这两个接口
- 可能是：外部接口（不在43个SES主接口内）、KCOS接口、或新增接口
- **修复方法**：从对应XML文档补充字段定义到 field_definitions.robot，或确认接口来源

## 已知 Bug（May 24 更新）

| Bug | 根因 | 修复 |
|-----|------|------|
| 12000021 全部测试 | field_definitions.robot 缺少 `Get Interface 12000021` | ✅ 已添加 |
| 12000020 全部测试 | field_definitions.robot 缺少 `Get Interface 12000020` | ✅ 已添加 |
| 12000021 strategy_no 必填标记错误 | req_list 未包含 strategy_no | ✅ 已修复：Append To List ${req_list} strategy_no |
| 12000020 70个测试全部失败 | 服务器返回 2101 `非授权功能号` | ⚠️ 服务端授权配置问题，非测试用例问题 |
| 12000021 非必填测试失败 | field_definitions.robot 缺少 `批量操作类型` 字段；服务器视其为必填但 XML 中无定义 | ⚠️ 需服务端确认 FIX ID 后补充 |
| 断言无中文名校验 | `非必填字段不传` / `非必填字段传空值` 只检查 error_code，不验证 msgtext 含字段中文名 | ✅ 已修复：添加 Should Contain ${msg_text} ${cn_name} |

## HTML报告

- `results_rem/log.html` — 8.6 MB
- `results_rem/report.html` — 309 KB

## XML解析关键代码

```python
import re
# <test>元素的status在子元素<status>中，不在属性上
test_blocks = re.findall(r'<test\b[^>]*\bname="([^"]*)"[^>]*>(.*?)</test>', content, re.DOTALL)
for name, body in test_blocks:
    m = re.search(r'^\s*<status\b[^>]*\bstatus="([^"]*)"', body, re.MULTILINE)
    # 匹配status属性值
```

## rebot命令格式（正确写法）

```bash
python -m robot rebot --output output.xml --log log.html --report report.html output.xml
# ↑ 输入文件必须放在参数最后一位
# subprocess.run中若顺序颠倒会报 return code 252
```
