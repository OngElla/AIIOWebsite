from pathlib import Path
import json
import re

src = Path("tmp_source_extract")
files = [
    "Ong - Week 1.json",
    "Ong - Week 2-OJT-Monitoring-Report-and-Learning-Journal.json",
    "Ong - Week 3 Report.json",
    "Ong - Week 4.json",
]

def clean(value):
    if value is None:
        return ""
    return re.sub(r"\s+", " ", value).strip()

def section(text, start, end):
    m = re.search(re.escape(start) + r"\s*(.*?)\s*" + re.escape(end), text, re.S)
    return clean(m.group(1)) if m else ""

result = []
for week_num, name in enumerate(files, 1):
    pages = json.loads((src / name).read_text(encoding="utf-8"))
    full = "\n".join(p["text"] for p in pages)
    full = re.sub(r"Document No\.: FM-CL-51-00.*?Effective Date: July 1, 2025", "", full, flags=re.S)
    full = re.sub(r"Innovation and Development Office.*?ojt@mapua\.edu\.ph", "", full, flags=re.S)
    activities = []
    current_date = ""
    for page in pages:
        for table in page["tables"]:
            for row in table:
                if len(row) != 5:
                    continue
                vals = [clean(v) for v in row]
                if vals[0] == "Date" or vals[1] == "Task / Activity":
                    continue
                if not any(vals[1:]):
                    continue
                if vals[0]:
                    current_date = vals[0]
                vals[0] = current_date
                activities.append(vals)
    meta = {}
    for page in pages:
        for table in page["tables"]:
            if len(table) >= 7 and all(len(r) == 2 for r in table[:7]):
                meta = {clean(k): clean(v) for k, v in table[:7]}
                break
        if meta:
            break
    objectives_match = re.search(r"1\. Weekly Tasks\s*List the goals or tasks assigned for this month\.\s*(.*?)\s*2\. Activities", full, re.S)
    objectives = []
    if objectives_match:
        objectives = [clean(x) for x in re.findall(r"Objective \d+:\s*(.*?)(?=Objective \d+:|$)", objectives_match.group(1), re.S)]
    result.append({
        "week": week_num,
        "meta": meta,
        "objectives": objectives,
        "activities": activities,
        "learning": section(full, "3. Learning and Skill Development", "4. Challenges and Solutions"),
        "challenges": section(full, "4. Challenges and Solutions", "5. Feedback Received"),
        "feedback": section(full, "5. Feedback Received", "6. Self-Assessment"),
    })

(src / "compiled_summary.json").write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")
print(json.dumps(result, indent=2, ensure_ascii=False))
