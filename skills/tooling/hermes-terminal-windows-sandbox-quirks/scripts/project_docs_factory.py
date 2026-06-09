#!/usr/bin/env python3
"""Project document factory helpers for batch-generating .docx / .xlsx /
.md files inside an `execute_code` call.

Companion to reference_mirror_scaffold.py: the mirror script handles
"create a directory tree + README placeholders"; this script handles
"populate that tree with real project documents (test plans, manuals,
config sheets, status memos) without going through `terminal` or
`write_file` (which both hit the CWD-bug on Windows hosts).

Why a single file: every document type in a project doc tree
(manual, test plan, config inventory, monitoring matrix) recurs
across projects. Copy/paste-ing the same python-docx / openpyxl
boilerplate from session to session is wasteful and error-prone —
this file captures the patterns that already work on this host.

Patterns captured (verified 2026-06-03 on WSL2 sandbox, project:
中金财富新策略执行平台):

  * make_docx() — generic .docx builder with cover, TOC, chapter
    heading helpers, and a flexible item list per chapter that
    supports prose, tables, bullets, code blocks, and H2 subheadings.
  * make_xlsx() — styled .xlsx builder for inventory / config /
    status sheets, with header fill/font auto-applied and a default
    column-width heuristic.
  * append_markdown() — append a section to an existing .md file
    without rewriting the whole file (use case: a series of phases
    each add a "## Phase N" section).
  * read_xls_legacy() — read .xls (BIFF) with xlrd; the .xls
    extension is BIFF format and openpyxl cannot open it. The
    default xlrd from pip dropped .xls support in 2.0+; pin
    xlrd==1.2.0.

Usage:
    exec(open(r"path/to/project_docs_factory.py").read())
    # then call make_docx(...) / make_xlsx(...) / append_markdown(...)
    # or copy the relevant function body into a fresh execute_code call.

Verified quirks fixed along the way (so you don't re-discover):

  1. Inside `make_docx`, never use `p` as a local variable name. The
     helper does `doc.save(p)`; if you also have a Paragraph object
     named `p` earlier in scope, Python's zipfile module chokes with
     `AttributeError: 'Paragraph' object has no attribute 'write'`.
     Use `path` / `full` / `out_path` instead.

  2. `openpyxl.Workbook().save()` does not need a default sheet
     created — there's always an active sheet. Don't call
     `wb.create_sheet()` just to make the first one.

  3. For xlsx cell styling, set `.font.size = Pt(10)` AFTER setting
     `.font = Font(...)`, not before — openpyxl ignores the size on
     the default Font and you get 11pt headers unexpectedly.

  4. xlrd .xls files: `pip install xlrd==1.2.0` is required; modern
     xlrd (2.0+) refuses .xls. The cell values are plain Python
     types (str/float/datetime); no need to "convert" them.

  5. WSL2 sandbox can read E:\\ via /mnt/e/ from terminal() but
     docx/xlsx/md work directly through `open()` in execute_code;
     no WSL path translation needed inside Python.
"""

import os
from typing import List, Sequence, Tuple, Union

# ----- DOCX factory ----------------------------------------------------

# Lazy import: python-docx isn't always installed. We import inside the
# function so that callers using only the xlsx / md helpers don't need
# it.

def make_docx(
    out_path: str,
    title: str,
    sections: Sequence[Tuple[str, List[Union[str, Tuple]]]],
    subtitle: str = "项目文档  |  金证上海总部",
    meta: str = "文档版本: V1.0  |  编写日期: 2026-06-03  |  文档密级: 内部公开",
    page_margin_cm: Tuple[float, float, float, float] = (2.0, 2.0, 2.5, 2.5),
) -> str:
    """Write a Chinese-style .docx with cover page, table of contents,
    and a sequence of chapters.

    Args:
        out_path:  absolute path to the .docx file. Parent dir is
                   created if needed.
        title:     H0 cover title (centered).
        sections:  list of (chapter_h1, items) where each item is one of:
                     - str: plain paragraph
                     - ("h2", "text"): H2 subheading
                     - ("p", "text"): paragraph
                     - ("bullet", "text"): bulleted list
                     - ("code", "text"): monospace code/console block
                     - ("table", header_list, row_list, widths_cm_or_None):
                       data table. widths_cm is a list aligned with header.
        subtitle / meta: cover-page secondary lines.
        page_margin_cm: (top, bottom, left, right) in cm.

    Returns:
        The out_path actually written.

    Naming: do NOT use `p` as a local var inside this function — see
    pitfall #1 in the module docstring.
    """
    from docx import Document
    from docx.shared import Pt, Cm
    from docx.enum.text import WD_ALIGN_PARAGRAPH

    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    doc = Document()

    # Page setup
    for sec in doc.sections:
        sec.top_margin    = Cm(page_margin_cm[0])
        sec.bottom_margin = Cm(page_margin_cm[1])
        sec.left_margin   = Cm(page_margin_cm[2])
        sec.right_margin  = Cm(page_margin_cm[3])

    # Cover
    t = doc.add_heading(title, level=0)
    t.alignment = WD_ALIGN_PARAGRAPH.CENTER
    sub_p = doc.add_paragraph()
    sub_r = sub_p.add_run(subtitle)
    sub_r.font.size = Pt(10.5)
    sub_r.italic = True
    sub_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    doc.add_paragraph(meta)
    doc.add_page_break()

    # Table of contents
    doc.add_heading("目录", level=1)
    for h1, _ in sections:
        doc.add_paragraph(h1, style="List Number")
    doc.add_page_break()

    # Chapters
    for h1, items in sections:
        doc.add_heading(h1, level=1)
        for entry in items:
            if isinstance(entry, str):
                doc.add_paragraph(entry)
            elif isinstance(entry, tuple) and entry[0] == "h2":
                doc.add_heading(entry[1], level=2)
            elif isinstance(entry, tuple) and entry[0] == "p":
                doc.add_paragraph(entry[1])
            elif isinstance(entry, tuple) and entry[0] == "bullet":
                doc.add_paragraph(entry[1], style="List Bullet")
            elif isinstance(entry, tuple) and entry[0] == "code":
                code_p = doc.add_paragraph()
                code_r = code_p.add_run(entry[1])
                code_r.font.name = "Consolas"
                code_r.font.size = Pt(9)
            elif isinstance(entry, tuple) and entry[0] == "table":
                _, header, rows, widths = entry
                tab = doc.add_table(rows=1, cols=len(header))
                tab.style = "Light Grid Accent 1"
                hdr_cells = tab.rows[0].cells
                for i, h in enumerate(header):
                    hdr_cells[i].text = h
                    for para in hdr_cells[i].paragraphs:
                        for run in para.runs:
                            run.bold = True
                            run.font.size = Pt(10)
                for row in rows:
                    cells = tab.add_row().cells
                    for i, v in enumerate(row):
                        cells[i].text = str(v)
                        for para in cells[i].paragraphs:
                            for run in para.runs:
                                run.font.size = Pt(9.5)
                if widths:
                    for row in tab.rows:
                        for i, w in enumerate(widths):
                            if i < len(row.cells):
                                row.cells[i].width = Cm(w)
    doc.save(out_path)
    return out_path


# ----- XLSX factory ----------------------------------------------------

def make_xlsx(
    out_path: str,
    sheets: Sequence[Tuple[str, Sequence[str], Sequence[Sequence]]],
) -> str:
    """Write a multi-sheet .xlsx with consistent header styling.

    Args:
        out_path:  absolute path to the .xlsx file.
        sheets:    list of (sheet_name, header_list, rows_list_of_lists).
                   First sheet is the default active sheet; the rest are
                   appended.

    Returns:
        out_path.

    The header row gets blue fill + white bold font + centered alignment.
    Data rows get left-aligned wrap_text. Column widths are auto-sized
    to max(header_value, row_value) length with a heuristic cap.
    """
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill, Alignment
    from openpyxl.utils import get_column_letter

    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    wb = Workbook()
    fill = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")
    font = Font(name="微软雅黑", size=11, bold=True, color="FFFFFF")
    align_hdr = Alignment(horizontal="center", vertical="center")
    align_body = Alignment(horizontal="left", vertical="center", wrap_text=True)

    for idx, (name, header, rows) in enumerate(sheets):
        if idx == 0:
            ws = wb.active
            ws.title = name
        else:
            ws = wb.create_sheet(name)
        # Header
        ws.append(header)
        for cell in ws[1]:
            cell.fill = fill
            cell.font = font
            cell.alignment = align_hdr
        # Body
        for row in rows:
            ws.append(row)
            for cell in ws[ws.max_row]:
                cell.alignment = align_body
        # Auto column width (capped at 40)
        n_cols = len(header)
        widths = [4] * n_cols
        for j in range(n_cols):
            max_len = len(str(header[j]))
            for row in rows:
                if j < len(row):
                    max_len = max(max_len, len(str(row[j])))
            widths[j] = min(max(max_len * 2, 10), 40)
        for j, w in enumerate(widths, 1):
            ws.column_dimensions[get_column_letter(j)].width = w
        ws.row_dimensions[1].height = 24

    wb.save(out_path)
    return out_path


# ----- Append to existing markdown ------------------------------------

def append_markdown(out_path: str, content: str) -> str:
    """Append `content` to an existing .md file. Creates the file
    (and parent dirs) if it doesn't exist. The content is appended
    verbatim, so pass your own leading blank line and '## Heading'
    if needed.
    """
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    mode = "a" if os.path.exists(out_path) else "w"
    with open(out_path, mode, encoding="utf-8") as f:
        f.write(content)
    return out_path


# ----- Read legacy .xls (BIFF) ----------------------------------------

def read_xls_legacy(path: str) -> List[List[List[str]]]:
    """Read a legacy .xls file (BIFF) into a list of sheets, where each
    sheet is a list-of-lists of strings.
    Requires `xlrd==1.2.0`. Modern xlrd (2.0+) refuses .xls.
    """
    import xlrd
    wb = xlrd.open_workbook(path)
    out: List[List[List[str]]] = []
    for sheet in wb.sheets():
        rows: List[List[str]] = []
        for r in range(sheet.nrows):
            row = []
            for c in range(sheet.ncols):
                v = sheet.cell_value(r, c)
                row.append(str(v) if v is not None else "")
            rows.append(row)
        out.append(rows)
    return out
