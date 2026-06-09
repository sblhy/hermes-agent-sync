# KSMP / 中金财富 项目 标准目录布局(91 子目录)

The canonical directory layout for any KSMP / 中金财富 /
策略执行-style project. Use this as the reference tree when
mirroring into a new project folder. Names are exact (Chinese
characters matter); use `os.makedirs(path, exist_ok=True)` so
existing dirs don't error.

## Top-level (11 dirs)

```
培训文档/
操作手册/
测试工具/
测试报告/
测试方案/
测试案例/
测试脚本/
测试计划/
版本归档/
环境布署/
银河证券POC/   # POC 阶段项目保留,无 POC 时可作占位
```

Excluded (don't mirror these — they're tool state, not project
artefacts):

```
.svn/            # SVN metadata
.claude/         # Claude session state
workspace/       # user workspace
GTU/             # tool state
JYBPU/           # tool state
MaCliApiTest_linux/  # the test project itself
malbmtest/       # tool state
KSMP_SES_接口测试/  # another test project
测试文档/         # legacy folder from the user's existing project
```

## Nested (full 91-dir tree, paste-ready)

```
培训文档/
操作手册/
测试工具/
测试报告/
测试报告/功能测试报告/
测试报告/安全扫描报告/
测试报告/性能测试报告/
测试报告/性能测试报告/1.5.1/
测试报告/性能测试报告/1.6.1/
测试报告/性能测试报告/T0_1.7.0.1/
测试报告/性能测试报告/T0跃然_1.7.0.2/
测试报告/性能测试报告/因子服务/
测试报告/性能测试报告/集群T0&高性能汇总报告/
测试报告/性能测试报告/高性能版本1.8.0.X/
测试方案/
测试案例/
测试案例/全业务回归/
测试案例/测试要点/
测试脚本/
测试脚本/华泰项目自动化测试/
测试脚本/华泰项目自动化测试/src/
测试脚本/华泰项目自动化测试/src/base_classes/
测试脚本/华泰项目自动化测试/src/factories/
测试脚本/华泰项目自动化测试/src/mapper/
测试脚本/华泰项目自动化测试/src/strategies/
测试脚本/华泰项目自动化测试/src/strategies/demo/
测试脚本/华泰项目自动化测试/src/strategies/smart_ipo/
测试脚本/华泰项目自动化测试/src/strategies/ssc/
测试脚本/华泰项目自动化测试/src/strategies/stop_loss/
测试脚本/华泰项目自动化测试/src/strategies/stop_profit/
测试脚本/华泰项目自动化测试/src/web/
测试脚本/华泰项目自动化测试/src/web/database/
测试脚本/华泰项目自动化测试/src/web/middleware/
测试脚本/华泰项目自动化测试/src/web/models/
测试脚本/华泰项目自动化测试/src/web/routers/
测试脚本/华泰项目自动化测试/src/web/services/
测试脚本/华泰项目自动化测试/src/web/session/
测试计划/
版本归档/
版本归档/KSMP_SES_1.0.0.0/
版本归档/KSMP_SES_1.1.5.1/
版本归档/KSMP_SES_1.1.6.0/
版本归档/KSMP_SES_1.5.0/
版本归档/KSMP_SES_1.5.0/KSMP_SES_1.5.0测试要点/
版本归档/KSMP_SES_1.5.1/
版本归档/KSMP_SES_1.5.1/KSMP_SES_1.5.1测试要点/
版本归档/KSMP_SES_1.5.2/
版本归档/KSMP_SES_1.5.3/
版本归档/KSMP_SES_1.6.1/
版本归档/KSMP_SES_1.6.1/KSMP_SES_1.6.1测试要点/
版本归档/KSMP_SES_1.6.2/
版本归档/KSMP_SES_1.6.2/KSMP_SES_1.6.2测试要点/
版本归档/KSMP_SES_1.7.0/
版本归档/KSMP_SES_1.7.0/KSMP_SES_1.7.0测试要点/
版本归档/KSMP_SES_1.7.0.1/
版本归档/KSMP_SES_1.7.0.1/KSMP_SES_1.7.0.1测试要点/
版本归档/KSMP_SES_1.7.0.2/
版本归档/KSMP_SES_1.7.0.2/KSMP_SES_1.7.0.2测试要点/
版本归档/KSMP_SES_1.7.0.3/
版本归档/KSMP_SES_1.7.0.3/KSMP_SES_1.7.0.3测试要点/
版本归档/KSMP_SES_1.8.0/
版本归档/KSMP_SES_1.8.0/KSMP_SES_1.8.0测试要点/
版本归档/KSMP_SES_1.9.0.3/
版本归档/KSMP_SES_1.9.0.3/KSMP_SES_1.9.0.3测试要点/
版本归档/KSMP_SES_1.9.0.5/
版本归档/KSMP_SES_1.9.0.5/KSMP_SES_1.9.0.5测试要点/
版本归档/KSMP_SES_1.9.0.6/
版本归档/KSMP_SES_1.9.0.6/KSMP_SES_1.9.0.6测试要点/
版本归档/KSMP_SES_1.9.0.7/
版本归档/KSMP_SES_1.9.0.7/KSMP_SES_1.9.0.7测试要点/
版本归档/KSMP_SES_1.9.0.9/
版本归档/KSMP_SES_1.9.0.9/KSMP_SES_1.9.0.9测试要点/
版本归档/KSMP_SES_1.10.0.0/
版本归档/KSMP_SES_1.10.0.0/KSMP_SES_1.10.0.0测试要点/
版本归档/KSMP_SES_1.10.1.0/
版本归档/KSMP_SES_1.10.1.0/KSMP_SES_1.10.1.0测试要点/
版本归档/KSMP_SES_1.10.3.0/
版本归档/KSMP_SES_1.10.3.0/KSMP_SES_1.10.3.0测试要点/
版本归档/KSMP_SES_1.13.0.0/
版本归档/KSMP_SES_1.13.0.0/KSMP_SES_1.13.0.0测试要点/
版本归档/KSMP_SES_1.13.0.0/KSMP_SES_1.13.0.0开发设计文档/
版本归档/KSMP_SES_1.13.2.0/
版本归档/KSMP_SES_1.13.2.0/KSMP_SES_1.13.2.0测试要点/
版本归档/KSMP_SES_1.13.2.0/KSMP_SES_1.13.2.0开发设计文档/
版本归档/KSMP_SES_1.13.4.0/
版本归档/KSMP_SES_1.13.4.0/KSMP_SES_1.13.4.0测试要点/
版本归档/KSMP_SES_1.13.4.0/KSMP_SES_1.13.4.0开发设计文档/
版本归档/KSMP_SSS_0.1.2.0/
版本归档/KSMP_SSS_0.1.2.0/KSMP_SSS_0.1.2.0(R)_测试要点/
环境布署/
银河证券POC/
```

## Drop-in Python to create the tree

```python
import os

DIRS = """培训文档/
操作手册/
测试工具/
测试报告/
测试报告/功能测试报告/
测试报告/安全扫描报告/
测试报告/性能测试报告/
测试报告/性能测试报告/1.5.1/
测试报告/性能测试报告/1.6.1/
测试报告/性能测试报告/T0_1.7.0.1/
测试报告/性能测试报告/T0跃然_1.7.0.2/
测试报告/性能测试报告/因子服务/
测试报告/性能测试报告/集群T0&高性能汇总报告/
测试报告/性能测试报告/高性能版本1.8.0.X/
测试方案/
测试案例/
测试案例/全业务回归/
测试案例/测试要点/
测试脚本/
测试脚本/华泰项目自动化测试/
测试脚本/华泰项目自动化测试/src/base_classes/
测试脚本/华泰项目自动化测试/src/factories/
测试脚本/华泰项目自动化测试/src/mapper/
测试脚本/华泰项目自动化测试/src/strategies/demo/
测试脚本/华泰项目自动化测试/src/strategies/smart_ipo/
测试脚本/华泰项目自动化测试/src/strategies/ssc/
测试脚本/华泰项目自动化测试/src/strategies/stop_loss/
测试脚本/华泰项目自动化测试/src/strategies/stop_profit/
测试脚本/华泰项目自动化测试/src/web/database/
测试脚本/华泰项目自动化测试/src/web/middleware/
测试脚本/华泰项目自动化测试/src/web/models/
测试脚本/华泰项目自动化测试/src/web/routers/
测试脚本/华泰项目自动化测试/src/web/services/
测试脚本/华泰项目自动化测试/src/web/session/
测试计划/
版本归档/KSMP_SES_1.0.0.0/
版本归档/KSMP_SES_1.1.5.1/
版本归档/KSMP_SES_1.1.6.0/
版本归档/KSMP_SES_1.5.0/KSMP_SES_1.5.0测试要点/
版本归档/KSMP_SES_1.5.1/KSMP_SES_1.5.1测试要点/
版本归档/KSMP_SES_1.5.2/
版本归档/KSMP_SES_1.5.3/
版本归档/KSMP_SES_1.6.1/KSMP_SES_1.6.1测试要点/
版本归档/KSMP_SES_1.6.2/KSMP_SES_1.6.2测试要点/
版本归档/KSMP_SES_1.7.0/KSMP_SES_1.7.0测试要点/
版本归档/KSMP_SES_1.7.0.1/KSMP_SES_1.7.0.1测试要点/
版本归档/KSMP_SES_1.7.0.2/KSMP_SES_1.7.0.2测试要点/
版本归档/KSMP_SES_1.7.0.3/KSMP_SES_1.7.0.3测试要点/
版本归档/KSMP_SES_1.8.0/KSMP_SES_1.8.0测试要点/
版本归档/KSMP_SES_1.9.0.3/KSMP_SES_1.9.0.3测试要点/
版本归档/KSMP_SES_1.9.0.5/KSMP_SES_1.9.0.5测试要点/
版本归档/KSMP_SES_1.9.0.6/KSMP_SES_1.9.0.6测试要点/
版本归档/KSMP_SES_1.9.0.7/KSMP_SES_1.9.0.7测试要点/
版本归档/KSMP_SES_1.9.0.9/KSMP_SES_1.9.0.9测试要点/
版本归档/KSMP_SES_1.10.0.0/KSMP_SES_1.10.0.0测试要点/
版本归档/KSMP_SES_1.10.1.0/KSMP_SES_1.10.1.0测试要点/
版本归档/KSMP_SES_1.10.3.0/KSMP_SES_1.10.3.0测试要点/
版本归档/KSMP_SES_1.13.0.0/KSMP_SES_1.13.0.0测试要点/
版本归档/KSMP_SES_1.13.0.0/KSMP_SES_1.13.0.0开发设计文档/
版本归档/KSMP_SES_1.13.2.0/KSMP_SES_1.13.2.0测试要点/
版本归档/KSMP_SES_1.13.2.0/KSMP_SES_1.13.2.0开发设计文档/
版本归档/KSMP_SES_1.13.4.0/KSMP_SES_1.13.4.0测试要点/
版本归档/KSMP_SES_1.13.4.0/KSMP_SES_1.13.4.0开发设计文档/
版本归档/KSMP_SSS_0.1.2.0/KSMP_SSS_0.1.2.0(R)_测试要点/
环境布署/
银河证券POC/""".strip().splitlines()

def ensure_tree(target):
    os.makedirs(target, exist_ok=True)
    for rel in DIRS:
        os.makedirs(os.path.join(target, rel), exist_ok=True)

# Example:
# ensure_tree(r"E:\\金证上海总部\\中金财富新策略执行平台")
```

If you want to walk an existing reference tree to discover the
dirs (preferred when the layout might have changed), use the
`mirror_scaffold(reference_root, target_root)` helper from
`hermes-terminal-windows-sandbox-quirks/scripts/reference_mirror_scaffold.py`.

## Why this list lives in `references/` not in SKILL.md

The 91-dir list is project-specific, not a class-level rule.
If the user comes back with a slightly different layout
(e.g. 100 dirs, or with an extra `mock/` subdir), the answer
should be "walk the reference, don't paste this list". So
this file gets stale fast; the umbrella SKILL.md points to
it, not duplicates it.
