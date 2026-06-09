# Real-Content Anchors for KSMP / 中金财富 项目

A cheat-sheet of concrete values to ground your generated
content in. Copy-paste from here instead of re-extracting from
the project every session.

## CF 11 固定入参(11 个公共字段,所有接口必填)

| FIX ID | 含义 | 备注 |
| --- | --- | --- |
| 8810 | 客户号 | |
| 8811 | 委托方式 | |
| 8820 | 营业部代码 | |
| 8822 | 业务类别 | |
| 8823 | 资金账户 | |
| 8826 | 股东代码 | |
| 8830 | 操作员 | |
| 8842 | 节点编号 | **适配器占位值,先检此项** |
| 8910 | 客户端 IP | |
| 8912 | 客户端 MAC | |
| 8920 | 业务流水号 | 每接口唯一 |
| 8927 | 业务标识 | 可选 |

`Get All Base Params` 关键字遍历 `in_list` 全部字段不跳过。
适配器公共字段(8920/8826 等)在 fixpram + unfixpram 双份存在,
仅从 unfixpram 删除不触发 -243003(适配器从 fixpram 读)。

## 业务接口编号(KSMP SES)

- 12xxxxx = 业务方调用接口
  - 12000001 = 条件单委托
  - 12000007 = 启停接口
  - 12000030 = 普通单委托
  - 12000031 = 普通单撤单
  - 12001001 = 委托查询
  - 12001003 = 委托查询(扩展)
  - 12001005 = 成交查询
  - 12001006 = 子委托查询
- 103xxxxx = 适配器透传接口
  - 10388101 = 条件单委托/普通单委托
  - 10388102 = 普通单撤单
  - 10388120 = 启停
  - 10388301 = 委托查询
  - 10388312 = 成交查询
  - 10388315 = 子委托查询
- 8xxxxx = KCOS 柜面
- 6xxxxx = KCOS 查询
- 4xxxxx = KCOS 事务

## 错误码

| 码 | 含义 | 处理 |
| --- | --- | --- |
| 0 | 成功 | - |
| -1 | 系统异常 | 联系研发 |
| -243003 | 字段缺失(适配器从 fixpram 读不到) | 检查 Get Common Params |
| 90001 | 适配器内部错误(适配器 103xxxxx 验证顺序) | 看适配器日志,先检 8842 占位值 |
| -100001 | 柜台拒绝 | 看柜台返回 |

注意:**适配器 (103xxxxx) 返回 90001 而非 -243003**,验证顺序
先检 8842 的占位值。

## 字段值约定

- STKBD (625) 有效值:`'00'` / `'10'`(非 `'SH'` / `'XX'`)
- trade_board (60180) → `'00'`
- 8920 → `1010010088` 示例格式
- 9101 非必填
- 38 / 48 / 9101 透传业务字段,删除才会真正触发 -243003

## 文档类型对照表

| 类型 | 模板(参考) | 中金财富项目计划 |
| --- | --- | --- |
| 操作手册 | 策略执行/操作手册/对接T2柜台操作手册.doc | 中金财富-对接KCOS柜台操作手册.docx |
| 部署文档 | 新策略平台部署文档.docx (V1.2) | 中金财富-测试/生产环境部署手册.docx |
| 接口文档 | 极速交易系统-*.docx (4 份) | KS4_SES_策略业务接口.docx + 接口转换 xlsx (8 sheet) |
| 测试方案 | KSMP策略管理平台项目_SES_功能测试方案V1.0.docx | KSMP_SES_中金财富_*.docx (3 份) |
| 版本归档 | 23 个 KSMP_SES_x.x.x.x 子目录 | 按实际发布顺序从 1.0.0.0 起 |

## 关键文件命名

- 适配器 XML: `maAdapterKCos.xml` / `maAdapterKCos_utf8.xml`
- 主配置: `maServer.xml` / `maServiceMds.xml` / `maServiceOms.xml`
- 授权: `maOem.xml`(在有效期内)
- 知识库: `knowledge_base.md` / `knowledge_base.json` / `KnowledgeBase_KSMP_SES.md`
- 适配器设计方案: `KS4_SES_交易中台适配器设计方案.md`
- 接口映射表: `【中金财富】新策略平台接口转换_YYYYMMDD.xlsx`(8 sheet)
- 手工测试用例: `【中金财富】新策略平台接口转换_手工测试用例_YYYYMMDD[_合并版].xlsx`
- 测试报告: `KSMP_SES_x.x.x.x(R)_*测试报告.doc`
- 系统升级说明: `KSMP_SES_x.x.x.x(R)_系统升级说明.xlsm`

## 网络端口(生产/测试通用)

| 源 | 目标 | 端口 | 协议 | 说明 |
| --- | --- | --- | --- | --- |
| maAdapter | KCOS 前置 | 7700 | TCP | 委托上行 |
| KCOS 前置 | maAdapter | 7701 | TCP | 回报下行 |
| maAdapter | maServer | 8090 | HTTP | 配置拉取 |
| SES BPU | maAdapter | 34000 | TCP | 队列订阅 |
| SES BPU | maAdapter | 34001/35011 | TCP | 订阅+推送 |
| WEB 端 | SES BPU | 8070/8093 | HTTP | WEB 入口 |
| 运维端 | 数据库 | 15002 | TCP | 运维库 |
| ZooKeeper | ZooKeeper | 2181/2888/3888 | TCP | ZK 集群 |
| 数据库 | - | 15002 | TCP | MySQL |

## 数据库命名(中金财富版)

`kcif_` 前缀(KSMP 是 `ksmp_` 前缀):

- `kcif_cust` = 客户信息
- `kcif_prdt` = 静态信息
- `kcif_ses` = 执行引擎
- `kcif_ses_hist` = 历史
- `kcif_sett` = 日终
- `kcif_sp` = 系统参数
- `kcif_sm` = 系统管理
- `kcif_omp` = 运维平台
- `kcif_web` = WEB 端

## RF 6.1.1 测试框架

- 公共关键字数:44 个(在 `common.robot`)
- 业务关键字:在 `business_keywords.robot`
- 测试用例:932 个
- 工程位置:`MaCliApiTest_linux/`
- 关键字调用模式:
  ```robotframework
  ${resp}=    Call Api    12000030    ${fixpram}    ${unfixpram}
  Should Be Equal    ${resp}[msgcode]    ${0}
  ```
- 错误陷阱:IF/END 块里别用 `${{${var}}}`(NameError);
  用 `Run Keyword If    ${var} == -1    Fail    ...` 单行
- 必填字段验证时其他字段填 TEST_ 前缀占位值
- 占位值统一 TEST_ 前缀(如 `TEST_C001`)
- FOR 循环内不打印日志

## 监控指标分类(摘自 操作手册-监控指标.xlsx)

- 基础资源:CPU/内存/磁盘/网卡
- 进程:maAdapter/SES/BPU 存活
- 业务:委托/回报 TPS、队列堆积、策略运行数
- 接口:-243003/90001/-1 频次
- 日终:清算/报表/归档耗时
- 网络:ZK 状态、maServer 推送延迟

告警级别:
- P0 致命(立即,<5min):数据丢失/核心流程中断
- P1 严重(15min):主要功能不可用
- P2 一般(1h):次要功能
- P3 提示(次日):建议优化

## 联系人

- 运维一线:内线 8001
- 研发二线:ksmp-support@kingdom.com.cn
- 中金业务方:内线 6001(运营部)
- 中金技术:内线 6666(技术保障部)
