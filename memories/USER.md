中金财富/金证上海总部，MaCliApiTest KSMPSES+RF6.1.1。中文简洁。

偏好: 1)先陈述理解再执行; 2)RF缩进1tab; 3)FOR内不打印; 4)占位TEST_; 5)非必填不传; 6)fixpram/unfixpram分离+Ma Cli Call Test; 7)变量JSON字符串格式; 8)多场景按组+标签。

RF6.x: Evaluate用$var, IF用Run Keyword If单行。固定入参8810-8920。MaCliApiTest返回{msgcode:N,body:[...]}。STKBD(625)有效00/10。模型分工: 分析/MiniMax, 代码评审/DeepSeek。批量执行: 用户说"按优先级"时直接做不打断。
§
新发现偏好：1) 验证必填字段时其他字段必须填真实占位值；2) 讨厌FOR循环内调试日志；3) 测试数据用TEST_前缀。**合并优于拆分：**同一字段的两段验证（映射+落库）应合并为一条用例。
§
RF 6.x IF条件语法偏好（2026-05-25确认）：
- 使用 `Run Keyword If    ${var} == -1    Fail    ...` 单行格式，不使用 IF/END 块
- 错误格式：`IF    ${{${msg_code} == -1}}` 在IF/END块中会导致NameError: name 'msg_code' is not defined
- RF 6.x中IF条件是Python表达式，`${var}` 直接写在条件中会触发NameError
§
**模型分工（2026-05-29确认）：**
- 分析/讨论/确认方案 → MiniMax-M2.7（主会话直接处理）
- RF测试用例设计/评审、编程语言相关 → delegate_task → DeepSeek-V4-Flash
§
偏好：问题修复优先于分析报告。列出问题后直接问"是否需要我处理"，用户说"先修复高中风险"表示想要直接动手改代码。DeepSeek用于代码评审，不是让我自己评审。沟通要简洁，给出方案后问"需要我处理吗"。
§
**模型分工（2026-05-29确认）：**
- 分析/讨论/确认方案 → MiniMax-M2.7（主会话直接处理）
- RF测试用例设计/评审、编程语言相关 → delegate_task → DeepSeek-V4-Flash

**批量执行偏好（2026-06-02 强化）：**
- 用户说"按优先级批量修复"+"先1，然后2"时，意味着"按既定方向直接做，不要中途打断问"——前一轮"等用户决策优先级"是不必要的
- clarify() 在用户已给出明确方向后调用 → 用户超时无响应 = 不想被打断
- 正确做法：用户指令清晰时 → 先备份再批量执行；执行完统一报告
- 倾向：每个 todo 完成后**直接进入下一个 todo**，不询问"是否继续"
§
中金财富 新策略平台 xlsx 项目文档处理: 见 skill xlsx-document-repair。覆盖 styles.xml 修复、8-sheet 接口映射表解析、11-列手工测试用例模板生成。