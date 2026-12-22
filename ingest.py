import json
import re
import pdfplumber

PDF_PATH = "user_uploaded_files/ttl=63d/user_uploaded/Problem 1 KLH_Document.pdf"

# Exact tables visually verified from rendered pages (PDF pages 4 and 15 are embedded images)
RECOVERED_TABLES = [
    {
        "section": "Absolute Grading Table (i)",
        "printed_page": 16,
        "pdf_page": 15,
        "type": "table",
        "text": (
            "Absolute Grading Table (PDF p.15 / Printed p.16):\n"
            "Performance | Letter Grade | Grade Point | Percentage of marks\n"
            "Outstanding | O | 10 | 90 - 100\n"
            "Excellent | A+ | 9 | 80 - 89\n"
            "Very Good | A | 8 | 70 - 79\n"
            "Good | B+ | 7 | 60 - 69\n"
            "Above Average | B | 6 | 50 - 59\n"
            "Average | C | 5 | 46 - 49\n"
            "Pass | P | 4 | 40 - 45\n"
            "Fail | F | 0 | 0 - 39\n"
            "Absent | AB | 0 | Absent"
        ),
    },
    {
        "section": "Relative Grading Table (ii)",
        "printed_page": 16,
        "pdf_page": 15,
        "type": "table",
        "text": (
            "Relative Grading Table (PDF p.15 / Printed p.16):\n"
            "Relative grading is only applicable to a section of a course in which the number of registered students is greater than or equal to 25. "
            "Choice of grading system is decided by the Course Coordinator with due approval of Dean Academics and is specified in the course handout.\n"
            "Letter Grade | Grade Point | Grade Calculation\n"
            "O | 10 | total marks >= 90% and total marks >= mean + 1.50σ\n"
            "A+ | 9 | μ + 0.50σ <= total marks < μ + 1.50σ\n"
            "A | 8 | μ <= total marks < μ + 0.50σ\n"
            "B+ | 7 | μ - 0.50σ <= total marks < μ\n"
            "B | 6 | μ - 1.00σ <= total marks < μ - 0.50σ\n"
            "C | 5 | μ - 1.25σ <= total marks < μ - 1.00σ\n"
            "P | 4 | μ - 1.50σ <= total marks < μ - 1.25σ or >= 40\n"
            "F | 0 | total marks < μ - 1.50σ or total marks <= 39\n"
            "AB | 0 | Absent\n"
            "Note: μ is the mean mark of the class excluding the marks of those students who scored >= 90 percent and <= 40 percent after rounding percentages to the next highest integer. σ is the standard deviation of the marks."
        ),
    },
    {
        "section": "Academic Flexibilities & Degree Combinations Matrix",
        "printed_page": 5,
        "pdf_page": 4,
        "type": "table",
        "text": (
            "Degree Combinations Matrix (Major Flexibility vs. Program Add-on) (PDF p.4 / Printed p.5):\n"
            "No Program Add-On: B.Tech. | B.Tech. (Honors) | B.Tech. (Honors through Research) | B.Tech. (Honors through Innovation) | B.Tech. (Honors through Experiential Learning)\n"
            "Program Add-On Specialization: B.Tech. with Specialization | B.Tech. (Honors) with Specialization | B.Tech. (Honors through Research) with Specialization | B.Tech. (Honors through Innovation) with Specialization | B.Tech. (Honors through Experiential Learning) with Specialization\n"
            "Program Add-On Minor: B.Tech. with Minor | B.Tech. (Honors) with Minor | B.Tech. (Honors through Research) with Minor | B.Tech. (Honors through Innovation) with Minor | B.Tech. (Honors through Experiential Learning) with Minor\n"
            "Program Add-On Double Major: B.Tech. with Second Major | B.Tech. (Honors) with Second Major | B.Tech. (Honors through Research) with Second Major | B.Tech. (Honors through Innovation) with Second Major | B.Tech. (Honors through Experiential Learning) with Second Major"
        ),
    },
    {
        "section": "Assessment & Evaluation — Weightage and Pass Requirements",
        "printed_page": 13,
        "pdf_page": 12,
        "type": "table",
        "text": (
            "College of Engineering Evaluation Weightage & Minimum Pass Percent Table (PDF p.12 / Printed p.13):\n"
            "College / School Name: College of Engineering\n"
            "Semester-In Evaluation (Weightage in percent) (A): 60%\n"
            "Sem End Examination (Weightage in percent) (B): 40%\n"
            "Minimum requirement for pass percent (A+B): 40%\n"
            "Minimum requirement for pass percent (B - Sem End Examination): 40%"
        ),
    },
]

# Known section headers in KLH_Document.pdf (exact titles)
KNOWN_HEADERS = [
    "Program Educational Objectives (PEOs)",
    "Program Outcomes & Program Specific Outcomes (PO & PSO)",
    "Program Rules & Regulations",
    "Admission Eligibility Criteria",
    "Program Structure and Curriculum",
    "Course Credit Structure:",
    "Course Precedence:",
    "Academic Flexibilities",
    "Major Flexibilities:",
    "Program Add-ons:",
    "Registration Process",
    "Key Guidelines:",
    "Registration Flexibilities:",
    "Summer Term Registration:",
    "Course Categories",
    "Requirements for the award of Degree",
    "Multiple Entry and Exit System",
    "Branch Transfer",
    "Academic Bank of Credits",
    "Award of Class",
    "Award of Medals",
    "Course Flexibilities",
    "Attendance calculation in a course",
    "Attendance requirements leading to promotion",
    "Attendance-based marks",
    "Attendance waiver",
    "Compensatory (Extra) attendance policy",
    "Course-based promotion and detention policy",
    "Eligibility for appearing Sem-End Examination",
    "Assessment & Evaluation",
    "Semester-In Evaluation",
    "Semester-End Evaluation",
    "Absence in Assessment and Examination",
    "Make-up Exams:",
    "Remedial Exams:",
    "Remedial Classes Policy",
    "Assessment of Project/Research based Courses",
    "Grading Process",
    "Course handout",
    "Betterment",
    "Supplementary",
    "Revaluation",
    "Credit Transfer",
    "Credit Transfer Through MOOCs:",
    "Semester Promotion policy",
    "Counselling procedure",
    "Academic Counselling:",
    "Career Counselling:",
    "Psychological Counselling:",
    "Mentor-Mentee allocation",
    "Academic Counselling Board",
    "Rustication policy",
    "Malpractice penalty policy",
    "Plagiarism Penalty Policy",
    "Terminology",
    "FAQs",
]

header_set = {h.rstrip(':').lower(): h.rstrip(':') for h in KNOWN_HEADERS}

def clean_line(line: str) -> str:
    return re.sub(r'\s+', ' ', line).strip()

chunks = []
chunk_id = 1
current_section = "Program Educational Objectives (PEOs)"

with pdfplumber.open(PDF_PATH) as pdf:
    for i, page in enumerate(pdf.pages):
        pdf_page = i + 1
        printed_page = pdf_page + 1
        raw_text = page.extract_text() or ""
        lines = [clean_line(l) for l in raw_text.splitlines()]
        
        # Filter running header/footer
        filtered = []
        for l in lines:
            if not l:
                continue
            if l.startswith("Y25: B.Tech. - Artificial Intelligence and Data Science"):
                continue
            if l == "Koneru Lakshmaiah Education Foundation (Deemed to be University)":
                continue
            filtered.append(l)
        
        # Split page into section-based blocks
        sec_title = current_section
        buf = []
        for l in filtered:
            key = l.rstrip(':').lower()
            if key in header_set:
                # flush previous buffer
                if buf:
                    body = "\n".join(buf).strip()
                    if len(body) >= 35:
                        chunks.append({
                            "id": f"C{chunk_id:03d}",
                            "section": sec_title,
                            "printed_page": printed_page,
                            "pdf_page": pdf_page,
                            "type": "text",
                            "text": body
                        })
                        chunk_id += 1
                    buf = []
                sec_title = header_set[key]
                current_section = sec_title
            else:
                buf.append(l)
        
        if buf:
            body = "\n".join(buf).strip()
            if len(body) >= 35:
                # Sub-chunk overly long sections (~1400 chars) with overlap
                if len(body) > 1600:
                    parts = []
                    cur = []
                    cur_len = 0
                    for line in buf:
                        if cur_len + len(line) > 1300 and cur:
                            parts.append("\n".join(cur))
                            cur = cur[-2:]  # small overlap
                            cur_len = sum(len(x) for x in cur)
                        cur.append(line)
                        cur_len += len(line) + 1
                    if cur:
                        parts.append("\n".join(cur))
                    for p in parts:
                        chunks.append({
                            "id": f"C{chunk_id:03d}",
                            "section": sec_title,
                            "printed_page": printed_page,
                            "pdf_page": pdf_page,
                            "type": "text",
                            "text": p.strip()
                        })
                        chunk_id += 1
                else:
                    chunks.append({
                        "id": f"C{chunk_id:03d}",
                        "section": sec_title,
                        "printed_page": printed_page,
                        "pdf_page": pdf_page,
                        "type": "text",
                        "text": body
                    })
                    chunk_id += 1

# Append recovered structured tables
for tbl in RECOVERED_TABLES:
    chunks.append({
        "id": f"T{chunk_id:03d}",
        "section": tbl["section"],
        "printed_page": tbl["printed_page"],
        "pdf_page": tbl["pdf_page"],
        "type": "table",
        "text": tbl["text"],
    })
    chunk_id += 1

with open("artifacts/file_generation/ttl=63d/intermediate/klh_chunks.json", "w") as f:
    json.dump(chunks, f, indent=2, ensure_ascii=False)

print(f"Created {len(chunks)} section-aware chunks ({sum(1 for c in chunks if c['type']=='table')} structured table chunks).")
for c in chunks[:8]:
    print(f"  {c['id']} | p.{c['printed_page']} (PDF p.{c['pdf_page']}) | {c['section']} | {len(c['text'])} chars")
print("  ...")
for c in chunks[-5:]:
    print(f"  {c['id']} | p.{c['printed_page']} (PDF p.{c['pdf_page']}) | {c['section']} | {c['type']} | {len(c['text'])} chars")
