# styles.xml 修复演进史（2026-06-01 落地）

## 现象

`openpyxl.load_workbook()` 报以下错误之一：

```
TypeError: Fill() takes no arguments
TypeError: expected <class 'openpyxl.styles.fills.Fill'>
IndexError: list index out of range
```

## 根因

项目里的 xlsx 是**手工维护的接口映射表**，长期被 Excel 打开-编辑-保存。某次保存异常导致 `xl/styles.xml` 自身结构错乱（fill 节点无属性）。后续 openpyxl 解析时无法构造 Fill 对象。

更糟糕的是：worksheet xml 里每个单元格还引用 `s="N"` 指向 styles.xml 的索引。styles.xml 损坏/缺失后，openpyxl 找不到对应索引就 IndexError。

## 修复演进

### v1（记忆里写错的版本）
```python
# 删 styles.xml + 重新打包
with zipfile.ZipFile(...) as zout:
    for item in zin.infolist():
        if item.filename == "xl/styles.xml": continue
        zout.writestr(item, zin.read(item.filename))
```
**失败**：openpyxl 仍报 `IndexError: list index out of range`（cell `s="N"` 引用不存在的样式）

### v2（用最小 styles.xml 替换）
```python
MIN_STYLES = '''<?xml version="1.0" ...>
<styleSheet ...>
  <cellXfs count="1"><xf/></cellXfs>  ← 只有 1 个样式
</styleSheet>'''
```
**失败**：cell 引用 `s="5"` 仍越界（索引 5 > 实际 1）

### v3（v2 + 清 cell `s="N"`）
```python
txt = re.sub(r'\s+s="\d+"', '', txt)  # 清 cell 引用
```
**失败**：column 维度的 `style="N"` 仍引用，越界

### v4（最终——v3 + 清 col `style=` + row `customFormat=1`）
```python
txt = re.sub(r'\s+s="\d+"', '', txt)           # <c s="N">
txt = re.sub(r'\s+style="\d+"', '', txt)       # <col style="N">
txt = re.sub(r'\s+customFormat="1"', '', txt)  # <row customFormat="1">
```
**成功**：openpyxl 能完整读出所有数据

## 最终代码

```python
import zipfile, shutil, os, re

def fix_xlsx_styles(in_path):
    """删 styles.xml + 清空 worksheet 中所有 style 引用"""
    tmp = in_path + ".tmp.zip"
    with zipfile.ZipFile(in_path, 'r') as zin, zipfile.ZipFile(tmp, 'w', zipfile.ZIP_DEFLATED) as zout:
        for item in zin.infolist():
            data = zin.read(item.filename)
            if item.filename == "xl/styles.xml":
                continue  # 直接删除
            if item.filename.startswith("xl/worksheets/") and item.filename.endswith(".xml"):
                txt = data.decode("utf-8", errors="ignore")
                txt = re.sub(r'\s+s="\d+"', '', txt)
                txt = re.sub(r'\s+style="\d+"', '', txt)
                txt = re.sub(r'\s+customFormat="1"', '', txt)
                data = txt.encode("utf-8")
            zout.writestr(item, data)
    if os.path.exists(in_path): os.remove(in_path)
    shutil.move(tmp, in_path)
```

## 副作用

修复后的 xlsx **不再保留原始样式**（颜色/字体/列宽/合并单元格全部丢失）。但**所有单元格数据完整**——足以满足"对比接口字段"和"生成新手工用例"的需求。

## 不推荐的替代方案

- **LibreOffice 转换**：`soffice --headless --convert-to xlsx` —— 环境依赖（用户工作机不总有装）
- **openpyxl 直接 save()**：会把内存里的对象重新写成新 styles.xml，但**读都读不进来**就无从 save
- **保留 styles.xml 修内部节点**：太复杂，xlsx 是 zip 包但 styles.xml 内部是嵌套 XML，结构差异大

## 记忆纠错

旧记忆（MiniMax-M2.7 项目 memory）写的是：
> "xlsx styles.xml损坏修复: zipfile解压→删除xl/styles.xml→重新压缩"

**这是 v1 简化版，实际不够**。已在本 skill 完整记录 v1→v4 演进，下次遇到 styles.xml 损坏直接用 v4 即可。
