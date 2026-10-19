from pathlib import Path
import json
from docx import Document

files = [
    Path(r"C:\Users\Euan\Downloads\Ong_September Monthly Report.docx"),
    Path(r"C:\Users\Euan\Downloads\Ong_October Monthly Report.docx"),
]

out_dir = Path("tmp_monthly_comments")
out_dir.mkdir(exist_ok=True)

for path in files:
    doc = Document(path)
    data = {
        "path": str(path),
        "paragraphs": [
            {"index": i, "style": p.style.name if p.style else None, "text": p.text}
            for i, p in enumerate(doc.paragraphs)
        ],
        "tables": [
            {
                "index": ti,
                "rows": [[cell.text for cell in row.cells] for row in table.rows],
            }
            for ti, table in enumerate(doc.tables)
        ],
        "headers": [
            {
                "paragraphs": [p.text for p in section.header.paragraphs],
                "tables": [[[c.text for c in row.cells] for row in t.rows] for t in section.header.tables],
            }
            for section in doc.sections
        ],
        "footers": [
            {"paragraphs": [p.text for p in section.footer.paragraphs]}
            for section in doc.sections
        ],
    }
    target = out_dir / f"{path.stem}.json"
    target.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    print(target.resolve())
