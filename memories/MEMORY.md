MaCliApiTest API 接受 FIX ID（数字域）而非英文字段名。Get Base Params 关键词应直接以 FIX ID 作为 key（如 60001=客户端策略编号），测试用例也用 FIX ID 调用，英文名转换层不再需要。设计变更影响全部 932 个测试用例 + common.robot 44 个 Get Base Params + business_keywords.robot。
§
KCOS/KSMP字段类型: KCOS(103xxxx)→8个KCOS*文档.xml(有type), KSMP/SES(12xxxx)→KS4_SES_策略业务接口.xml(有type)。根标签root, 接口标签lbm, 字段标签in/out。xlsx styles.xml损坏修复: zipfile解压→删除xl/styles.xml→重新压缩。
§
RF fixpram/unfixpram分割逻辑(2026-05-27更新): 现在Call Api关键字内部用Get Common Params获取固定入参，不再从params_dict分割。Evaluate变量引用用$var。每次修改RF关键字后必须单元测试验证。
§
适配器(103xxxxx)返回90001非-243003,验证顺序先检8842的占位值。Get FIX ID From English Name/获取字段中文名已加KCOS fallback。field_definitions 10388101已移4函数字段。Verify Out Params用JSON内嵌+Evaluate。279条English→FIX映射已加27个KCOS接口。
§
[UPDATE 2026-06-01] xlsx styles.xml 修复 v4: 必须删 styles.xml + 正则清 worksheet 中三处引用 (cell s="\d+" / col style="\d+" / row customFormat="1")，仅删 styles.xml 会报 IndexError 列越界。完整脚本见 skill xlsx-document-repair/references/styles-xml-repair-evolution.md。
§
本机 WSL2 (不是 git-bash): 盘符在 /mnt/{c,d,e}。Hermes terminal/write_file/read_file 自动注入 `cd <windows cwd>` 因 sandbox 是 Linux 必失败,目录其实存在。绕过:terminal workdir="/tmp"+ /mnt/e/...; 文件读写走 execute_code+open()。workdir 参数拒绝中文。详见 skill hermes-terminal-windows-sandbox-quirks §Symptom 1b(2026-06-03)。
§
RF业务测试新规范(2026-06-08落地): ①fixpram/unfixpram分离→Ma Cli Call Test(源码C:\Python311\Lib\site-packages\MaCliApiTest\MaCliApiTest.py,入参必须是JSON字符串非dict,内部isinstance→json.loads走gbk)。②trademode=B, functype: 查询=Q/业务=B。③test_data: __init__.robot存${FIX_COMMON} JSON,各接口存${BIZ_fid_N} JSON(数字字段去引号如38:100非"100"→SetValueN)。④Get XXX Fix Params: json.loads→加8815→json.dumps返字符串; Get XXX Biz Params: 直接返${BIZ_fid_${group}}。⑤负向用例: json.loads(str)→Remove→json.dumps。⑥test_data场景注释# ===== 组N_描述 =====, 用例名引用描述(如"策略委托_涨停买入")。
§
RF业务测试调用规范(2026-06-08确认): 1)MaCliCallTest的fixpram/unfixpram必须传JSON字符串(非dict)，方法内部isinstance(str)→json.loads处理gbk编码；2)查询接口functype=Q，业务接口functype=B；3)JSON中数值字段用实际数字(38:100)非字符串("38":"100")，否则SetValueS而非SetValueN；4)测试用例中文名与文件名统一，从文件名提取(fid_cn_业务测试.robot→用例前缀fid_cn)；5)多场景用${BIZ_fid_N} JSON字符串变量，场景名描述业务含义。
§
中文金融信息搜索: Bing/Google 被封或结果差时，用 Sogou (搜狗) 搜索 `https://www.sogou.com/web?query=...` 效果好，能搜到东财/雪球/知乎等国内站点内容。Bing 的 cn.bing.com 也能用但结果偏向英文。