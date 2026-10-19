from pathlib import Path
from html import escape
import json
from docx import Document

ROOT = Path("output/supervisor_comments")
QA = Path("tmp_monthly_comments/qa")
QA.mkdir(parents=True, exist_ok=True)

files = [
    ROOT / "September 2026 Supervisor Feedback and Comments.docx",
    ROOT / "October 2026 Supervisor Feedback and Comments.docx",
]

summaries = []
for path in files:
    doc = Document(path)
    text = "\n".join(p.text for p in doc.paragraphs) + "\n" + "\n".join(
        c.text for t in doc.tables for row in t.rows for c in row.cells
    )
    month = "September" if "September" in path.name else "October"
    assert f"{month} 2026 Supervisor Feedback and Comments" in text
    assert "Draft for Supervisor Review" in text
    assert "Feedback Summary" in text
    assert "Supervisor Comments" in text
    assert "Ella S. Ong" in text
    assert "Dr. John Paul T. Cruz" in text
    assert "Supervisor Signature" in text
    assert len(doc.sections) == 1
    assert round(doc.sections[0].page_width / 914400, 2) == 8.5
    assert round(doc.sections[0].page_height / 914400, 2) == 11.0

    blocks = []
    for p in doc.paragraphs:
        value = p.text.strip()
        if not value:
            continue
        if value.endswith("Supervisor Feedback and Comments"):
            blocks.append(f"<h1>{escape(value)}</h1>")
        elif value in ("Draft for Supervisor Review",):
            blocks.append(f"<p class='subtitle'>{escape(value)}</p>")
        elif value in ("Feedback Summary", "Supervisor Comments"):
            blocks.append(f"<h2>{escape(value)}</h2>")
        else:
            blocks.append(f"<p>{escape(value)}</p>")

    # Insert tables after title/subtitle in their document order for this simple one-page layout.
    meta = doc.tables[0]
    meta_html = ["<table class='meta'>"]
    for row in meta.rows:
        meta_html.append("<tr>" + "".join(
            f"<td class='label'>{escape(row.cells[i].text)}</td>" if i == 0 else f"<td>{escape(row.cells[i].text)}</td>"
            for i in range(2)
        ) + "</tr>")
    meta_html.append("</table>")

    sig = doc.tables[1]
    sig_html = "<table class='sig'><tr><td>Supervisor Signature</td><td>Date</td></tr><tr><td>&nbsp;</td><td>&nbsp;</td></tr></table>"

    # Reassemble using known paragraph order.
    body = blocks[0] + blocks[1] + "".join(meta_html) + "".join(blocks[2:]) + sig_html
    html = f"""<!doctype html><html><head><meta charset='utf-8'><style>
      @page {{ size: Letter; margin: .8in 1in; }}
      body {{ font-family: 'Times New Roman', serif; font-size: 11pt; color: #000; margin: 0; line-height: 1.08; }}
      h1 {{ text-align: center; font-size: 16pt; margin: 0 0 3pt; }}
      .subtitle {{ text-align: center; font-style: italic; font-size: 10pt; margin: 0 0 12pt; }}
      h2 {{ font-size: 12pt; margin: 10pt 0 4pt; }}
      p {{ text-align: justify; margin: 0 0 7pt; }}
      table {{ width: 100%; border-collapse: collapse; table-layout: fixed; }}
      .meta td {{ border: 1px solid #aaa; padding: 5pt; font-size: 10pt; }}
      .meta .label {{ width: 24%; font-weight: bold; background: #eaf2f8; }}
      .sig {{ margin-top: 14pt; }}
      .sig td {{ width: 50%; text-align: center; padding: 5pt; font-size: 9.5pt; font-weight: bold; }}
      .sig tr:last-child td {{ border-top: 1px solid #808080; height: 24pt; }}
    </style></head><body>{body}</body></html>"""
    html_path = QA / f"{month.lower()}.html"
    html_path.write_text(html, encoding="utf-8")
    summaries.append({"month": month, "path": str(path.resolve()), "bytes": path.stat().st_size, "html": str(html_path.resolve())})

print(json.dumps(summaries, indent=2))
