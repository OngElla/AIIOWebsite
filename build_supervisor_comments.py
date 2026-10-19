from pathlib import Path

from docx import Document
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor

OUT_DIR = Path("output/supervisor_comments")
OUT_DIR.mkdir(parents=True, exist_ok=True)

FONT = "Times New Roman"


def style_run(run, size=11, bold=False, italic=False):
    run.font.name = FONT
    rpr = run._element.get_or_add_rPr()
    fonts = rpr.get_or_add_rFonts()
    fonts.set(qn("w:ascii"), FONT)
    fonts.set(qn("w:hAnsi"), FONT)
    run.font.size = Pt(size)
    run.bold = bold
    run.italic = italic
    run.font.color.rgb = RGBColor(0, 0, 0)


def style_paragraph(paragraph, size=11, bold=False, italic=False, alignment=None, before=0, after=6):
    if not paragraph.runs:
        paragraph.add_run("")
    for run in paragraph.runs:
        style_run(run, size, bold, italic)
    paragraph.alignment = alignment
    paragraph.paragraph_format.space_before = Pt(before)
    paragraph.paragraph_format.space_after = Pt(after)
    paragraph.paragraph_format.line_spacing = 1.08


def set_cell_margins(cell, value=100):
    tc_pr = cell._tc.get_or_add_tcPr()
    tc_mar = tc_pr.first_child_found_in("w:tcMar")
    if tc_mar is None:
        tc_mar = OxmlElement("w:tcMar")
        tc_pr.append(tc_mar)
    for side in ("top", "start", "bottom", "end"):
        el = tc_mar.find(qn(f"w:{side}"))
        if el is None:
            el = OxmlElement(f"w:{side}")
            tc_mar.append(el)
        el.set(qn("w:w"), str(value))
        el.set(qn("w:type"), "dxa")


def set_cell_shading(cell, fill):
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = tc_pr.find(qn("w:shd"))
    if shd is None:
        shd = OxmlElement("w:shd")
        tc_pr.append(shd)
    shd.set(qn("w:fill"), fill)


def add_heading(doc, text):
    p = doc.add_paragraph()
    p.style = doc.styles["Heading 1"]
    r = p.add_run(text)
    style_run(r, 12, True)
    p.paragraph_format.space_before = Pt(10)
    p.paragraph_format.space_after = Pt(4)
    p.paragraph_format.keep_with_next = True


def create_document(month, month_number, date_range, feedback, comments, output_name):
    doc = Document()
    section = doc.sections[0]
    section.page_width = Inches(8.5)
    section.page_height = Inches(11)
    section.top_margin = Inches(0.8)
    section.bottom_margin = Inches(0.8)
    section.left_margin = Inches(1.0)
    section.right_margin = Inches(1.0)

    title = doc.add_paragraph()
    title.style = doc.styles["Title"]
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = title.add_run(f"{month} Supervisor Feedback and Comments")
    style_run(r, 16, True)
    title.paragraph_format.space_after = Pt(3)

    subtitle = doc.add_paragraph("Draft for Supervisor Review")
    style_paragraph(subtitle, 10, italic=True, alignment=WD_ALIGN_PARAGRAPH.CENTER, after=12)

    details = [
        ("Student Name", "Ella S. Ong"),
        ("Student Number", "2021101542"),
        ("Program", "BS Computer Engineering"),
        ("Internship Company", "Mapua University - Artificial Intelligence Integration Office"),
        ("Supervisor", "Dr. John Paul T. Cruz"),
        ("Month Number", str(month_number)),
        ("Date Range", date_range),
    ]
    table = doc.add_table(rows=len(details), cols=2)
    table.style = "Table Grid"
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    for ri, (label, value) in enumerate(details):
        cells = table.rows[ri].cells
        cells[0].width = Inches(1.55)
        cells[1].width = Inches(4.95)
        for ci, text in enumerate((label, value)):
            cell = cells[ci]
            cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
            set_cell_margins(cell, 90)
            if ci == 0:
                set_cell_shading(cell, "EAF2F8")
            p = cell.paragraphs[0]
            p.text = text
            style_paragraph(p, 10, bold=(ci == 0), after=0)

    add_heading(doc, "Feedback Summary")
    p = doc.add_paragraph(feedback)
    style_paragraph(p, 11, alignment=WD_ALIGN_PARAGRAPH.JUSTIFY, after=7)

    add_heading(doc, "Supervisor Comments")
    p = doc.add_paragraph(comments)
    style_paragraph(p, 11, alignment=WD_ALIGN_PARAGRAPH.JUSTIFY, after=14)

    signature = doc.add_table(rows=2, cols=2)
    signature.alignment = WD_TABLE_ALIGNMENT.CENTER
    signature.autofit = False
    labels = [("Supervisor Signature", "Date"), ("", "")]
    for ri, row_values in enumerate(labels):
        for ci, text in enumerate(row_values):
            cell = signature.rows[ri].cells[ci]
            cell.width = Inches(3.25)
            set_cell_margins(cell, 80)
            p = cell.paragraphs[0]
            p.text = text
            style_paragraph(p, 9.5, bold=(ri == 0), alignment=WD_ALIGN_PARAGRAPH.CENTER, after=0)
    # Use only a top border on the signature entry row.
    for cell in signature.rows[1].cells:
        tc_pr = cell._tc.get_or_add_tcPr()
        borders = OxmlElement("w:tcBorders")
        top = OxmlElement("w:top")
        top.set(qn("w:val"), "single")
        top.set(qn("w:sz"), "6")
        top.set(qn("w:color"), "808080")
        borders.append(top)
        tc_pr.append(borders)

    doc.core_properties.title = f"{month} Supervisor Feedback and Comments"
    doc.core_properties.subject = "Draft based on the monthly OJT report"
    target = OUT_DIR / output_name
    doc.save(target)
    return target.resolve()


september_feedback = (
    "The intern's outputs for the early weeks of September were reviewed and accepted. "
    "Faculty participants expressed appreciation for the team's assistance during the AIIO training, "
    "and the intern's support in the succeeding training activities was also recognized. The submitted "
    "work showed continued effort in applying feedback, improving output quality, and completing assigned documentation."
)

september_comments = (
    "I observed that Ella demonstrated consistent engagement and adaptability throughout September. She completed the "
    "required internship documentation, participated in meetings and training activities, and contributed to the creation, "
    "testing, demonstration, and documentation of Custom GPT and AI-agent solutions. She also showed initiative in researching "
    "AI ethics, governance, smart tourism, and the capabilities of ChatGPT, Copilot, and related tools. When she encountered "
    "internet, account, credit, and feature limitations, she sought assistance, refined her prompts, and used practical alternatives "
    "to complete the assigned work. Moving forward, I encourage her to improve time management, complete outputs earlier, and "
    "communicate more proactively with the team and supervisor. Overall, she showed satisfactory performance and meaningful growth "
    "in both technical and professional skills."
)

october_feedback = (
    "The intern's effort and participation in the October activities were recognized. She contributed to project planning, "
    "the ChatGPT Agentic Workflow Guide, office support, and development of the OJT project. Further detailed feedback on the "
    "submitted guide and project outputs remains subject to the supervisor's final review."
)

october_comments = (
    "I observed that Ella made steady progress from project proposal preparation to the development of functional project modules. "
    "She applied prompt engineering, documentation, systems thinking, technical development, and problem-solving skills while working "
    "on the ChatGPT Agentic Workflow Guide and the OJT project. She also collaborated in group planning and adapted appropriately when "
    "ChatGPT could not connect directly to social media by revising the project approach to include manual posting and an AIIO webpage. "
    "Her initiative and technical learning were evident; however, she should improve task-completion speed, maintain more consistent "
    "communication with the group, and prioritize deliverables more evenly. I encourage her to continue refining the guide and project "
    "outputs, communicate progress regularly, and use a clear schedule to complete pending work on time."
)

paths = [
    create_document(
        "September 2026",
        2,
        "September 1-30, 2026",
        september_feedback,
        september_comments,
        "September 2026 Supervisor Feedback and Comments.docx",
    ),
    create_document(
        "October 2026",
        3,
        "October 1-15, 2026",
        october_feedback,
        october_comments,
        "October 2026 Supervisor Feedback and Comments.docx",
    ),
]

for path in paths:
    print(path)
