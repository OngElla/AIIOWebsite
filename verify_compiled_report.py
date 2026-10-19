from pathlib import Path
from zipfile import ZipFile
import hashlib
import json
import re
from docx import Document

src = Path(r"C:\Users\Euan\Downloads\Ong - September Monthy Report.docx")
out = Path(r"output\Ong - September Monthly Report Weeks 1-4.docx")
assert out.exists() and out.stat().st_size > 0
assert hashlib.sha256(src.read_bytes()).hexdigest().upper() == "240708F9CE1B146960AFA810E9CBAF5D7C5352F6B79A40C7496739E00518BD05"

doc = Document(out)
assert len(doc.sections) == 1
s = doc.sections[0]
assert round(s.page_width / 914400, 2) == 8.50
assert round(s.page_height / 914400, 2) == 11.00
assert round(s.left_margin / 914400, 2) == 1.25
assert round(s.right_margin / 914400, 2) == 1.25

header = " ".join(p.text for p in s.header.paragraphs) + " " + " ".join(c.text for t in s.header.tables for row in t.rows for c in row.cells)
footer = " ".join(p.text for p in s.footer.paragraphs)
assert "MONTHLY OJT MONITORING FORM AND LEARNING JOURNAL" in header
assert "Document No.: FM-CL-51-00" in header
assert "Innovation and Development Office" in footer
assert "ojt@mapua.edu.ph" in footer

all_text = "\n".join(p.text for p in doc.paragraphs) + "\n" + "\n".join(c.text for t in doc.tables for row in t.rows for c in row.cells)
for required in [
    "Ella S. Ong",
    "Weeks 1-4",
    "September 2-29, 2026",
    "Week 1  September 2-7, 2026  25 hours",
    "Week 2  September 9-15, 2026  38 hours",
    "Week 3  September 16-22, 2026  41 hours",
    "Week 4  September 23-29, 2026  36 hours",
    "Learning and Skill Development",
    "Challenges and Solutions",
    "Self Assessment",
    "Supervisor's Comments",
]:
    assert required in all_text, required

for forbidden in ["20226", "AI literary", "Map�a", "List the goals or tasks assigned", "Describe any difficulties encountered"]:
    assert forbidden not in all_text, forbidden

# Four weekly five-column activity tables, each with exactly one header row.
weekly = [t for t in doc.tables if len(t.columns) == 5]
assert len(weekly) == 4, len(weekly)
expected_rows = [9, 13, 16, 7]
for table, expected in zip(weekly, expected_rows):
    assert len(table.rows) == expected + 1, (len(table.rows), expected)
    assert [c.text for c in table.rows[0].cells] == ["Date", "Task / Activity", "Time Spent", "Deliverables", "Skills Developed"]

with ZipFile(out) as z:
    names = set(z.namelist())
    assert "word/header1.xml" in names
    assert "word/footer1.xml" in names
    assert any(name.startswith("word/media/") for name in names)
    document_xml = z.read("word/document.xml").decode("utf-8")
    assert document_xml.count("<w:tblHeader") >= 6
    assert "w:vMerge" in document_xml
    assert "<w:updateFields" in z.read("word/settings.xml").decode("utf-8")

summary = {
    "path": str(out.resolve()),
    "bytes": out.stat().st_size,
    "paragraphs": len(doc.paragraphs),
    "tables": len(doc.tables),
    "weekly_tables": len(weekly),
    "weekly_activity_rows": expected_rows,
    "header_preserved": True,
    "footer_preserved": True,
    "source_sha_preserved": True,
}
Path("tmp_source_extract/final_structural_qa.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
print(json.dumps(summary, indent=2))
