from pathlib import Path
from html import escape
from zipfile import ZipFile
from lxml import etree

DOCX = Path(r"output\Ong - September Monthly Report Weeks 1-4.docx")
HTML = Path(r"tmp_final_qa\report.html")
HTML.parent.mkdir(exist_ok=True)

NS = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"}

with ZipFile(DOCX) as z:
    root = etree.fromstring(z.read("word/document.xml"))
    header_root = etree.fromstring(z.read("word/header1.xml"))
    footer_root = etree.fromstring(z.read("word/footer1.xml"))


def text_of(node):
    parts = []
    for el in node.iter():
        local = etree.QName(el).localname
        if local == "t" and el.text:
            parts.append(el.text)
        elif local in ("br", "cr"):
            parts.append("\n")
        elif local == "tab":
            parts.append("\t")
    return "".join(parts)


def has_page_break(p):
    return bool(p.xpath(".//w:br[@w:type='page']", namespaces=NS))


def paragraph_html(p):
    if has_page_break(p):
        return '<div class="pagebreak"></div>'
    text = text_of(p).strip()
    if not text:
        return ""
    bold = bool(p.xpath(".//w:b", namespaces=NS))
    italic = bool(p.xpath(".//w:i", namespaces=NS))
    cls = "heading" if bold else "bodytext"
    inner = escape(text).replace("\n", "<br>")
    if italic:
        inner = f"<em>{inner}</em>"
    return f'<p class="{cls}">{inner}</p>'


def table_html(tbl):
    rows = tbl.xpath("./w:tr", namespaces=NS)
    parsed = []
    active = {}
    starts = {}
    for ri, tr in enumerate(rows):
        cells = []
        col = 0
        for tc in tr.xpath("./w:tc", namespaces=NS):
            span_nodes = tc.xpath("./w:tcPr/w:gridSpan/@w:val", namespaces=NS)
            span = int(span_nodes[0]) if span_nodes else 1
            vm = tc.xpath("./w:tcPr/w:vMerge", namespaces=NS)
            vm_val = vm[0].get(f"{{{NS['w']}}}val") if vm else None
            if vm and vm_val != "restart":
                if col in active:
                    starts[active[col]]["rowspan"] += 1
                col += span
                continue
            cell = {"text": text_of(tc).strip(), "colspan": span, "rowspan": 1, "col": col}
            cells.append(cell)
            starts[(ri, col)] = cell
            if vm_val == "restart":
                active[col] = (ri, col)
            else:
                active.pop(col, None)
            col += span
        parsed.append(cells)
    max_cols = max((sum(c["colspan"] for c in row) for row in parsed), default=1)
    cls = f"cols-{max_cols}"
    lines = [f'<table class="{cls}">']
    for ri, row in enumerate(parsed):
        lines.append("<tr>")
        for cell in row:
            tag = "th" if ri == 0 and max_cols > 1 else "td"
            attrs = ""
            if cell["colspan"] > 1:
                attrs += f' colspan="{cell["colspan"]}"'
            if cell["rowspan"] > 1:
                attrs += f' rowspan="{cell["rowspan"]}"'
            content = escape(cell["text"]).replace("\n", "<br>") or "&nbsp;"
            lines.append(f"<{tag}{attrs}>{content}</{tag}>")
        lines.append("</tr>")
    lines.append("</table>")
    return "".join(lines)


body = root.find("w:body", namespaces=NS)
blocks = []
for child in body:
    local = etree.QName(child).localname
    if local == "p":
        html = paragraph_html(child)
        if html:
            blocks.append(html)
    elif local == "tbl":
        blocks.append(table_html(child))

header = escape(" ".join(t.strip() for t in header_root.xpath(".//w:t/text()", namespaces=NS) if t.strip()))
footer = escape(" | ".join(t.strip() for t in footer_root.xpath(".//w:t/text()", namespaces=NS) if t.strip()))

css = r"""
@page { size: Letter; margin: 0.82in 1.25in 0.85in 1.25in; }
* { box-sizing: border-box; }
body { font-family: 'Times New Roman', serif; font-size: 10.5pt; color: #000; margin: 0; }
.fixed-header { position: fixed; top: -0.62in; left: 0; right: 0; text-align: center; font-size: 5.5pt; font-weight: bold; white-space: nowrap; }
.fixed-footer { position: fixed; bottom: -0.55in; left: 0; right: 0; text-align: center; font-size: 5.5pt; white-space: nowrap; }
p { margin: 0; }
.heading { font-size: 11pt; font-weight: bold; margin: 7pt 0 4pt; page-break-after: avoid; }
.bodytext { margin: 2pt 0 4pt; }
.pagebreak { page-break-before: always; }
table { width: 100%; border-collapse: collapse; table-layout: fixed; margin: 0 0 4pt; page-break-inside: auto; }
tr { page-break-inside: avoid; }
th, td { border: 0.7pt solid #000; padding: 4pt 3.5pt; vertical-align: top; overflow-wrap: break-word; }
th { text-align: center; font-weight: bold; }
.cols-5 { font-size: 9pt; }
.cols-5 th:nth-child(1), .cols-5 td:nth-child(1) { width: 16.3%; text-align: center; }
.cols-5 th:nth-child(2), .cols-5 td:nth-child(2) { width: 23.1%; }
.cols-5 th:nth-child(3), .cols-5 td:nth-child(3) { width: 12.7%; text-align: center; }
.cols-5 th:nth-child(4), .cols-5 td:nth-child(4) { width: 23.1%; }
.cols-5 th:nth-child(5), .cols-5 td:nth-child(5) { width: 24.8%; }
.cols-3 { font-size: 9pt; }
.cols-2 { font-size: 9.5pt; }
.cols-1 { font-size: 9.5pt; text-align: justify; }
"""

HTML.write_text(
    "<!doctype html><html><head><meta charset='utf-8'><style>" + css + "</style></head><body>"
    + f'<div class="fixed-header">{header}</div><div class="fixed-footer">{footer}</div>'
    + "".join(blocks)
    + "</body></html>",
    encoding="utf-8",
)
print(HTML.resolve())
