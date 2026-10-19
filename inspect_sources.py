from pathlib import Path
import json
import pdfplumber
from docx import Document

pdfs = [
    Path(r"C:\Users\Euan\Downloads\Ong - Week 1.pdf"),
    Path(r"C:\Users\Euan\Downloads\OJT Files\Ong - Week 2-OJT-Monitoring-Report-and-Learning-Journal.pdf"),
    Path(r"C:\Users\Euan\Downloads\OJT Files\Ong - Week 3 Report.pdf"),
    Path(r"C:\Users\Euan\Downloads\OJT Files\Ong - Week 4.pdf"),
]
template = Path(r"C:\Users\Euan\Downloads\Ong - September Monthy Report.docx")
out = Path("tmp_source_extract")
out.mkdir(exist_ok=True)

for pdf_path in pdfs:
    pages = []
    with pdfplumber.open(pdf_path) as pdf:
        for i, page in enumerate(pdf.pages, 1):
            text = page.extract_text(x_tolerance=2, y_tolerance=3) or ""
            tables = page.extract_tables()
            pages.append({"page": i, "text": text, "tables": tables})
    (out / f"{pdf_path.stem}.json").write_text(
        json.dumps(pages, indent=2, ensure_ascii=False), encoding="utf-8"
    )

doc = Document(template)
data = {
    "sections": [
        {
            "width": s.page_width,
            "height": s.page_height,
            "top": s.top_margin,
            "bottom": s.bottom_margin,
            "left": s.left_margin,
            "right": s.right_margin,
            "header_distance": s.header_distance,
            "footer_distance": s.footer_distance,
            "orientation": str(s.orientation),
        }
        for s in doc.sections
    ],
    "paragraphs": [
        {"i": i, "style": p.style.name if p.style else None, "text": p.text}
        for i, p in enumerate(doc.paragraphs)
    ],
    "tables": [],
}
for ti, table in enumerate(doc.tables):
    rows = []
    for ri, row in enumerate(table.rows):
        rows.append([cell.text for cell in row.cells])
    data["tables"].append({"i": ti, "rows": rows})
(out / "template_structure.json").write_text(
    json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8"
)
print(json.dumps({"pdfs": [str(p) for p in pdfs], "template": str(template), "output": str(out.resolve())}, indent=2))
