# KCOS → SES XML配置核对结果（2026-05-26）

## 核对文件
- **XML配置**: `D:\中金财富新策略执行平台\maAdapterKCos.xml`（用户最新下载）
- **设计文档**: `D:\中金财富新策略执行平台\KS4_SES_交易中台适配器设计方案.md`
- **字段映射表**: `D:\中金财富新策略执行平台\【中金财富】新策略平台接口转换.xlsx`

---

## 一、功能号映射错误（A类问题）

| # | KCOS功能号 | XML当前dst | Excel正确dst | 说明 |
|---|---|---|---|---|
| 1 | 10388101 | 12000001 | **12000001** | ✅ XML正确 |
| 2 | 10388101（普通单） | **缺失module** | **12000020** | ❌ 缺少独立module |
| 3 | 10388102 | 12000003 | **12000021** | ❌ 普通单撤单，dst应为12000021 |
| 4 | 10388120 | 12000007 | 12000007 | ✅ 正确 |
| 5 | 10388301（策略查询） | 12001001 | **12001001** | ✅ 正确 |
| 6 | 10388301（委托查询） | **缺失module** | **12001003** | ❌ 缺少独立module |
| 7 | 10388312 | 12001005 | 12001005 | ✅ 正确 |
| 8 | 10388315 | 12001004 | 12001004 | ✅ 正确 |

**关键错误**: `10388102 → 12000003`（撤单映射到了错误的功能号，且与条件单委托的目标相同，这是物理上不可能的）。

**缺少的module**:
- `10388101 → 12000020`（普通单委托，字段比条件单少很多，直接映射为主）
- `10388301 → 12001003`（委托查询，与12001001共用大部分字段）

---

## 二、Output（应答方向）section 全部缺失（A类问题）

所有6个业务module的 `<output>` section 字段数均为 **0**。

根据Excel，每个接口都有完整出参映射。

---

## 三、Expression函数名错误（B类问题）

| XML中的错误写法 | 设计文档正确定义 |
|---|---|
| `T4=FN_PACK_SP(V4)` | `T1=FN_PACK_SP()` |
| `T3=FN_BUILD_STRATEGY_PARAM(V4)` | `FN_PARSE_ORDER_ATTR(fixTag)` |

---

## 四、缺少反向字典（B类问题）

| 字典名 | 方向 | XML状态 |
|---|---|---|
| Ses2KCos_ExeStatus | SES→KCOS | ❌ 缺失 |
| Ses2KCos_OrderAttrKey | SES→KCOS | ❌ 缺失 |
| Ses2KCos_Channel | SES→KCOS | ❌ 缺失 |

---

## 五、Excel与设计文档的功能号差异（需确认）

| 业务 | 设计文档 | Excel |
|---|---|---|
| 普通单委托 | 12000030 | **12000020** |
| 普通单撤单 | 12000002 + 12000031 | **12000021** |
| 委托查询 | 12001001 | **12001001 + 12001003** |

---

## 六、核对方法

### 读取Excel
```python
import zipfile, xml.etree.ElementTree as ET
path = r"D:\中金财富新策略执行平台\【中金财富】新策略平台接口转换.xlsx"
with zipfile.ZipFile(path, 'r') as z:
    ss_raw = ET.parse(z.open('xl/sharedStrings.xml')).getroot()
    ns = {'ns': 'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}
    shared = [''.join(t.text or '' for t in si.findall('.//ns:t', ns))
              for si in ss_raw.findall('.//ns:si', ns)]
```

### 读取XML配置
```python
import xml.etree.ElementTree as ET
path = r"D:\中金财富新策略执行平台\maAdapterKCos.xml"
with open(path, 'r', encoding='gbk') as f:
    root = ET.fromstring(f.read())
adapter = root.find('adapter')
for m in adapter.find('modules').findall('module'):
    src, dst = m.get('src'), m.get('dst')
    req = [dict(f.attrib) for f in (m.find('input') or ET.Element('x')).findall('field')]
    ans = [dict(f.attrib) for f in (m.find('output') or ET.Element('x')).findall('field')]
    print(f"{src}→{dst}: req={len(req)}, ans={len(ans)}")
```
