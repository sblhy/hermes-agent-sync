测试环境IP: 10.81.21.25 (2026-05-22 确认TCP通0.03s，10.210.6.221已拒绝连接)
§
RF format: keyword bodies in RESOURCE files (common.robot, business_keywords.robot) = 1 TAB character. ⚠️ May 21: user corrected — Tab (not 4 spaces) is required for RIDE compatibility. Byte-scan verify: `line[:1] == b'\t'`. Test .robot files still use 4 spaces for keyword bodies.
§
MaCliApiTest API 接受 FIX ID（数字域）而非英文字段名。Get Base Params 关键词应直接以 FIX ID 作为 key（如 60001=客户端策略编号），测试用例也用 FIX ID 调用，英文名转换层不再需要。设计变更影响全部 932 个测试用例 + common.robot 44 个 Get Base Params + business_keywords.robot。
§
May 21 Bug42修复+架构变更: FIELD_NAMES从docx提取英文名→fix_id映射。60180 trade_board从8个Get Params删除。Tab缩进:840行→1tab。干跑932/932 PASS。备份:common_bu/common_before_rm60180_*.robot, common_bu/common_before_tabfix_*.robot。
§
KCOS交易查询接口文档：E:/金证上海总部/malbmtest/MaCliApiTest/极速交易系统-交易查询接口接口文档.xml，575个功能号。20组KSMP内部接口中有7个在此：10302001/10302010/10303001/10303002/10303005/10303131/10309005。
§
May 23 终版架构: common.robot(~400KB)含71个Get Interface N关键字,每关键字返5值:field_map,cn_map,type_map,in_list,req_list。入参参与占位赋值,出参仅查询。数据源:KS4_SES_策略业务接口.xml(已有type+required)+KCOS XMLs。已删除:Get Params N(75),Get Placeholder Map,cn_names.py,interface_fields.py,${FIELD_NAMES}。SKILL:robot-framework-integration references/architecture-may23-final.md。
§
2026-05-23 架构整合完成：所有接口字段数据归一到 common.robot 的 Get Interface N 关键字（71个）。每接口返回5个list: ${field_map}/${cn_map}/${type_map}/${in_list}/${req_list}。field_map/cn_map含in+out全部字段，type_map/in_list/req_list仅<in>字段（出参不参与占位赋值）。占位值由 Get Placeholder By Type 按类型动态生成（INTEGER→1, CHAR(1)→0, VARCHAR→TEST_fix_id）。测试用例命名含中文: {fid}_{fix}_{en}_{cn}_{type}。Python模块(interface_fields.py/cn_names.py)已删除。SES XML现有type+required属性为唯一数据源。12000001: 96测试/87PASS。用户偏好：robot文件存储数据（便于用skill从文档重新生成），Remove在unfixpram上操作，断言含msgtext中文名校验。
§
已知RF测试Bug (2026-05-24):
1. 12000021 strategy_no必填BUG ✅已修复: req_list已加入strategy_no。服务器对strategy_no校验优先级>cash_acct/cash_acct_type，传占位TEST_60001→-243002"功能入参[策略编号]不是合法数值"，不传也-243002。
2. 12000020接口未授权(2101)→服务端配置问题，非测试用例问题。
§
2026-05-25: lbm_test_tool.py代码评审(8356行)，CSV导出Excel公式注入漏洞P0仍存在(saved_sort bug已修复)。Skill安装workaround: npx skills add在沙箱不可用，改用Python urllib直接下载GitHub raw到~/.hermes/skills/<name>/。已装brainstorming+find-skills。