from pathlib import Path
from zipfile import ZipFile
import hashlib
import json
from docx import Document
from docx.oxml.ns import qn

path = Path(r"C:\Users\Euan\Downloads\Ong - September Monthy Report.docx")
doc = Document(path)

def emu_in(v):
    return round(int(v) / 914400, 3) if v is not None else None

tables = []
for ti, table in enumerate(doc.tables):
    grid = table._tbl.tblGrid
    cols = [emu_in(gc.get(qn("w:w"))) for gc in grid.gridCol_lst] if grid is not None else []
    cell_info = []
    for ri, row in enumerate(table.rows[:2]):
        cell_info.append([
            {
                "text": c.text,
                "width_in": emu_in(c.width),
                "vertical": str(c.vertical_alignment),
                "paragraphs": [
                    {
                        "style": p.style.name if p.style else None,
                        "alignment": str(p.alignment),
                        "font": [
                            {
                                "name": r.font.name,
                                "size_pt": r.font.size.pt if r.font.size else None,
                                "bold": r.bold,
                                "italic": r.italic,
                            }
                            for r in p.runs
                        ],
                    }
                    for p in c.paragraphs
                ],
            }
            for c in row.cells
        ])
    tables.append({"index": ti, "style": table.style.name if table.style else None, "grid_in": cols, "sample": cell_info})

headers = []
footers = []
for si, sec in enumerate(doc.sections):
    headers.append({"section": si, "paragraphs": [p.text for p in sec.header.paragraphs], "tables": [[[c.text for c in row.cells] for row in t.rows] for t in sec.header.tables]})
    footers.append({"section": si, "paragraphs": [p.text for p in sec.footer.paragraphs], "tables": [[[c.text for c in row.cells] for row in t.rows] for t in sec.footer.tables]})

with ZipFile(path) as z:
    parts = []
    for name in z.namelist():
        data = z.read(name)
        parts.append({"path": name, "size": len(data), "sha256": hashlib.sha256(data).hexdigest()})

output = {"tables": tables, "headers": headers, "footers": footers, "package_parts": parts}
Path("tmp_source_extract/template_details.json").write_text(json.dumps(output, indent=2, ensure_ascii=False), encoding="utf-8")
print(json.dumps({"tables": tables, "headers": headers, "footers": footers}, indent=2, ensure_ascii=False))
