from __future__ import annotations

from copy import deepcopy
from pathlib import Path
import json
import re

from docx import Document
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor

REFERENCE = Path(r"C:\Users\Euan\Downloads\Ong - September Monthy Report.docx")
SOURCE_JSON = Path("tmp_source_extract/compiled_summary.json")
OUTPUT = Path("output/Ong - September Monthly Report Weeks 1-4.docx")
OUTPUT.parent.mkdir(exist_ok=True)

FONT = "Times New Roman"
BODY_SIZE = 10.5
TABLE_SIZE = 9
HEADER_SIZE = 9


def set_font(run, size=BODY_SIZE, bold=None, italic=None):
    run.font.name = FONT
    run._element.get_or_add_rPr().get_or_add_rFonts().set(qn("w:ascii"), FONT)
    run._element.get_or_add_rPr().get_or_add_rFonts().set(qn("w:hAnsi"), FONT)
    run.font.size = Pt(size)
    run.font.color.rgb = RGBColor(0, 0, 0)
    if bold is not None:
        run.bold = bold
    if italic is not None:
        run.italic = italic


def set_cell_margins(cell, top=65, start=65, bottom=65, end=65):
    tc = cell._tc
    tcPr = tc.get_or_add_tcPr()
    tcMar = tcPr.first_child_found_in("w:tcMar")
    if tcMar is None:
        tcMar = OxmlElement("w:tcMar")
        tcPr.append(tcMar)
    for margin, value in (("top", top), ("start", start), ("bottom", bottom), ("end", end)):
        node = tcMar.find(qn(f"w:{margin}"))
        if node is None:
            node = OxmlElement(f"w:{margin}")
            tcMar.append(node)
        node.set(qn("w:w"), str(value))
        node.set(qn("w:type"), "dxa")


def set_repeat_table_header(row):
    trPr = row._tr.get_or_add_trPr()
    tbl_header = OxmlElement("w:tblHeader")
    tbl_header.set(qn("w:val"), "true")
    trPr.append(tbl_header)


def prevent_row_split(row):
    trPr = row._tr.get_or_add_trPr()
    cant = OxmlElement("w:cantSplit")
    trPr.append(cant)


def set_cell_width(cell, inches):
    cell.width = Inches(inches)
    tcPr = cell._tc.get_or_add_tcPr()
    tcW = tcPr.first_child_found_in("w:tcW")
    if tcW is None:
        tcW = OxmlElement("w:tcW")
        tcPr.append(tcW)
    tcW.set(qn("w:w"), str(int(inches * 1440)))
    tcW.set(qn("w:type"), "dxa")


def style_paragraph(paragraph, size=BODY_SIZE, bold=False, italic=False, alignment=None, before=0, after=0, keep=False):
    if not paragraph.runs:
        paragraph.add_run("")
    for run in paragraph.runs:
        set_font(run, size, bold, italic)
    paragraph.alignment = alignment
    paragraph.paragraph_format.space_before = Pt(before)
    paragraph.paragraph_format.space_after = Pt(after)
    paragraph.paragraph_format.line_spacing = 1.0
    paragraph.paragraph_format.keep_with_next = keep


def clean_text(text):
    text = text or ""
    replacements = {
        "�": "'",
        "20226": "2026",
        "1 hours": "1 hour",
        "AI literary": "AI literacy",
        "Problem- Solving": "Problem-Solving",
        "AI- Assisted": "AI-Assisted",
        "governance- knowledge": "governance knowledge",
        "Ai tool": "AI tool",
    }
    for old, new in replacements.items():
        text = text.replace(old, new)
    return re.sub(r"\s+", " ", text).strip()


def merge_continuation_rows(rows):
    merged = []
    for row in rows:
        vals = [clean_text(v) for v in row]
        if not vals[1] and merged:
            for idx in range(2, 5):
                if vals[idx]:
                    merged[-1][idx] = clean_text(f"{merged[-1][idx]} {vals[idx]}")
            continue
        merged.append(vals)
    return merged


def hours_value(value):
    value = value.lower()
    h = re.search(r"(\d+(?:\.\d+)?)\s*hour", value)
    m = re.search(r"(\d+)\s*minute", value)
    return (float(h.group(1)) if h else 0.0) + (float(m.group(1)) / 60 if m else 0.0)


def add_heading(doc, text, level=1, page_break=False):
    if page_break:
        doc.add_page_break()
    p = doc.add_paragraph()
    p.style = doc.styles["List Paragraph"]
    p.paragraph_format.left_indent = Inches(0)
    r = p.add_run(text)
    set_font(r, 12 if level == 1 else 10.5, True)
    p.paragraph_format.space_before = Pt(8 if level == 1 else 5)
    p.paragraph_format.space_after = Pt(5 if level == 1 else 3)
    p.paragraph_format.keep_with_next = True
    return p


def add_single_cell_table(doc, text, size=10):
    table = doc.add_table(rows=1, cols=1)
    table.style = "Table Grid"
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    cell = table.cell(0, 0)
    set_cell_width(cell, 6.15)
    set_cell_margins(cell, top=100, start=110, bottom=100, end=110)
    cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.TOP
    p = cell.paragraphs[0]
    p.text = clean_text(text)
    style_paragraph(p, size=size, alignment=WD_ALIGN_PARAGRAPH.JUSTIFY, before=0, after=0)
    prevent_row_split(table.rows[0])
    return table


def add_info_table(doc):
    values = [
        ("Student Name", "Ella S. Ong"),
        ("Student Number", "2021101542"),
        ("Program", "BS Computer Engineering"),
        ("Internship Company", "Mapua University - Artificial Intelligence Integration Office"),
        ("Supervisor", "Dr. John Paul T. Cruz"),
        ("Week Number", "Weeks 1-4"),
        ("Date Range", "September 2-29, 2026"),
    ]
    table = doc.add_table(rows=len(values), cols=2)
    table.style = "Table Grid"
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    for ri, (label, value) in enumerate(values):
        for ci, text in enumerate((label, value)):
            cell = table.cell(ri, ci)
            set_cell_width(cell, 1.54 if ci == 0 else 4.61)
            set_cell_margins(cell, 55, 75, 55, 75)
            cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
            p = cell.paragraphs[0]
            p.text = text
            style_paragraph(p, size=10, bold=(ci == 0), before=0, after=0)
        prevent_row_split(table.rows[ri])
    return table


def add_week_table(doc, rows):
    headers = ["Date", "Task / Activity", "Time Spent", "Deliverables", "Skills Developed"]
    widths = [1.00, 1.42, 0.78, 1.42, 1.53]
    table = doc.add_table(rows=1, cols=5)
    table.style = "Table Grid"
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    hdr = table.rows[0]
    set_repeat_table_header(hdr)
    prevent_row_split(hdr)
    for ci, text in enumerate(headers):
        cell = hdr.cells[ci]
        set_cell_width(cell, widths[ci])
        set_cell_margins(cell, 70, 55, 70, 55)
        cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
        p = cell.paragraphs[0]
        p.text = text
        style_paragraph(p, size=HEADER_SIZE, bold=True, alignment=WD_ALIGN_PARAGRAPH.CENTER)

    start_by_date = {}
    end_by_date = {}
    for row_data in rows:
        row = table.add_row()
        prevent_row_split(row)
        for ci, text in enumerate(row_data):
            cell = row.cells[ci]
            set_cell_width(cell, widths[ci])
            set_cell_margins(cell, 65, 55, 65, 55)
            cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.TOP
            p = cell.paragraphs[0]
            p.text = clean_text(text)
            align = WD_ALIGN_PARAGRAPH.CENTER if ci in (0, 2) else WD_ALIGN_PARAGRAPH.LEFT
            style_paragraph(p, size=TABLE_SIZE, alignment=align)
        date = row_data[0]
        row_index = len(table.rows) - 1
        start_by_date.setdefault(date, row_index)
        end_by_date[date] = row_index

    for date, start in start_by_date.items():
        end = end_by_date[date]
        if end > start:
            merged = table.cell(start, 0).merge(table.cell(end, 0))
            merged.text = clean_text(date)
            merged.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.TOP
            set_cell_margins(merged, 65, 55, 65, 55)
            style_paragraph(merged.paragraphs[0], size=TABLE_SIZE, alignment=WD_ALIGN_PARAGRAPH.CENTER)
    return table


def extract_self_assessments():
    files = [
        "Ong - Week 1.json",
        "Ong - Week 2-OJT-Monitoring-Report-and-Learning-Journal.json",
        "Ong - Week 3 Report.json",
        "Ong - Week 4.json",
    ]
    result = []
    for filename in files:
        pages = json.loads((Path("tmp_source_extract") / filename).read_text(encoding="utf-8"))
        current = None
        scores = {}
        for page in pages:
            for table in page["tables"]:
                for row in table:
                    if len(row) != 3:
                        continue
                    vals = [clean_text(v) for v in row]
                    if vals[0] == "Criteria":
                        current = None
                        continue
                    if vals[0] and vals[1].isdigit():
                        current = vals[0]
                        scores[current] = {"rating": int(vals[1]), "comment": vals[2]}
                    elif not vals[0] and current and vals[2]:
                        scores[current]["comment"] = clean_text(scores[current]["comment"] + " " + vals[2])
        result.append(scores)
    return result


def add_self_assessment(doc, assessments):
    criteria = ["Task Completion", "Initiative & Proactivity", "Communication", "Time Management", "Learning Engagement"]
    reflections = {
        "Task Completion": "Completed assigned tasks and materials, generally on time, while continuing to improve speed and early completion.",
        "Initiative & Proactivity": "Sought assistance when needed and contributed during meetings, with a goal to be more proactive in group work.",
        "Communication": "Improved collaboration and brainstorming while continuing to communicate more consistently with interns and supervisors.",
        "Time Management": "Completed requirements within the allotted time, with room to finish tasks earlier and reduce delays.",
        "Learning Engagement": "Stayed engaged in learning activities and applied new knowledge, with continued emphasis on deeper participation.",
    }
    table = doc.add_table(rows=1, cols=3)
    table.style = "Table Grid"
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    widths = [1.55, 1.55, 3.05]
    headers = ["Criteria", "Weekly Ratings and Average", "Monthly Reflection"]
    for ci, text in enumerate(headers):
        c = table.rows[0].cells[ci]
        set_cell_width(c, widths[ci])
        set_cell_margins(c, 70, 65, 70, 65)
        c.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
        c.paragraphs[0].text = text
        style_paragraph(c.paragraphs[0], size=9, bold=True, alignment=WD_ALIGN_PARAGRAPH.CENTER)
    set_repeat_table_header(table.rows[0])
    prevent_row_split(table.rows[0])
    for criterion in criteria:
        ratings = [week[criterion]["rating"] for week in assessments if criterion in week]
        avg = sum(ratings) / len(ratings)
        rating_text = " / ".join(str(v) for v in ratings) + f" (Avg {avg:.2f})"
        row = table.add_row()
        prevent_row_split(row)
        for ci, text in enumerate((criterion, rating_text, reflections[criterion])):
            c = row.cells[ci]
            set_cell_width(c, widths[ci])
            set_cell_margins(c, 65, 65, 65, 65)
            c.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
            c.paragraphs[0].text = text
            align = WD_ALIGN_PARAGRAPH.CENTER if ci in (0, 1) else WD_ALIGN_PARAGRAPH.LEFT
            style_paragraph(c.paragraphs[0], size=9, alignment=align)
    return table


data = json.loads(SOURCE_JSON.read_text(encoding="utf-8"))
for week in data:
    week["activities"] = merge_continuation_rows(week["activities"])

doc = Document(REFERENCE)

# Clear the reference body while preserving the section properties, header, footer, styles, and media.
body = doc._element.body
for child in list(body):
    if child.tag != qn("w:sectPr"):
        body.remove(child)

# Keep the reference page system explicit.
section = doc.sections[0]
section.page_width = Inches(8.5)
section.page_height = Inches(11)
section.left_margin = Inches(1.25)
section.right_margin = Inches(1.25)
section.top_margin = Inches(1.0)
section.bottom_margin = Inches(1.0)
section.header_distance = Inches(0.5)
section.footer_distance = Inches(0.5)

add_info_table(doc)
add_heading(doc, "Monthly Objectives", level=1)
objectives = [
    "Explore the capabilities, limitations, and responsible use of ChatGPT, Custom GPTs, Microsoft Copilot, Copilot Studio, and Grok Bot agents.",
    "Create, demonstrate, test, and document Custom GPT solutions for enrollment guidance, PCM, syllabus-related tasks, and agentic workflows.",
    "Research AI ethics and governance, smart tourism applications, ChatGPT Edu capabilities, and AI agent creation mechanisms.",
    "Participate in onboarding, meetings, demonstrations, training sessions, office assistance, and collaborative project planning.",
    "Complete OJT requirements, weekly documentation, project proposals, and assigned deliverables within the required timelines.",
]
obj_table = doc.add_table(rows=1, cols=1)
obj_table.style = "Table Grid"
obj_table.alignment = WD_TABLE_ALIGNMENT.CENTER
obj_table.autofit = False
cell = obj_table.cell(0, 0)
set_cell_width(cell, 6.15)
set_cell_margins(cell, 90, 110, 90, 110)
cell.text = ""
for idx, objective in enumerate(objectives, 1):
    p = cell.paragraphs[0] if idx == 1 else cell.add_paragraph()
    p.text = f"Objective {idx}: {objective}"
    style_paragraph(p, size=10, before=0, after=2)

add_heading(doc, "Weekly Activities Learning and Challenges", level=1, page_break=True)
date_ranges = ["September 2-7, 2026", "September 9-15, 2026", "September 16-22, 2026", "September 23-29, 2026"]
for idx, week in enumerate(data):
    total = sum(hours_value(row[2]) for row in week["activities"])
    total_text = str(int(total)) if total.is_integer() else f"{total:g}"
    add_heading(doc, f"Week {week['week']}  {date_ranges[idx]}  {total_text} hours", level=2)
    add_week_table(doc, week["activities"])
    add_heading(doc, "Learning and Skill Development", level=2)
    add_single_cell_table(doc, week["learning"], size=9.5)
    add_heading(doc, "Challenges and Solutions", level=2)
    add_single_cell_table(doc, week["challenges"], size=9.5)

add_heading(doc, "Feedback Received", level=1)
feedback_table = doc.add_table(rows=1, cols=2)
feedback_table.style = "Table Grid"
feedback_table.alignment = WD_TABLE_ALIGNMENT.CENTER
feedback_table.autofit = False
for ci, text in enumerate(("Week", "Feedback")):
    c = feedback_table.rows[0].cells[ci]
    set_cell_width(c, 0.85 if ci == 0 else 5.30)
    set_cell_margins(c, 70, 65, 70, 65)
    c.paragraphs[0].text = text
    c.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
    style_paragraph(c.paragraphs[0], size=9.5, bold=True, alignment=WD_ALIGN_PARAGRAPH.CENTER)
set_repeat_table_header(feedback_table.rows[0])
for week in data:
    row = feedback_table.add_row()
    prevent_row_split(row)
    for ci, text in enumerate((f"Week {week['week']}", clean_text(week["feedback"]))):
        c = row.cells[ci]
        set_cell_width(c, 0.85 if ci == 0 else 5.30)
        set_cell_margins(c, 75, 75, 75, 75)
        c.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
        c.paragraphs[0].text = text
        style_paragraph(c.paragraphs[0], size=9.5, alignment=WD_ALIGN_PARAGRAPH.CENTER if ci == 0 else WD_ALIGN_PARAGRAPH.LEFT)

add_heading(doc, "Self Assessment", level=1)
p = doc.add_paragraph("Weekly ratings are shown in order from Week 1 through Week 4. The average summarizes September performance.")
style_paragraph(p, size=9.5, italic=True, after=4)
add_self_assessment(doc, extract_self_assessments())

add_heading(doc, "Supervisor's Comments", level=1)
supervisor = doc.add_table(rows=1, cols=1)
supervisor.style = "Table Grid"
supervisor.alignment = WD_TABLE_ALIGNMENT.CENTER
supervisor.autofit = False
c = supervisor.cell(0, 0)
set_cell_width(c, 6.15)
set_cell_margins(c, 90, 90, 90, 90)
c.text = "\n\n\n\n"
for p in c.paragraphs:
    style_paragraph(p, size=10)

# Set updateFields so page-related metadata refreshes when opened in Word.
settings = doc.settings._element
update = settings.find(qn("w:updateFields"))
if update is None:
    update = OxmlElement("w:updateFields")
    settings.append(update)
update.set(qn("w:val"), "true")

doc.core_properties.title = "September Monthly OJT Monitoring Report and Learning Journal"
doc.core_properties.subject = "Compilation of Weeks 1 to 4"
doc.save(OUTPUT)
print(OUTPUT.resolve())
