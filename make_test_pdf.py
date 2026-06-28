"""
Builds a small test PDF that mimics the real use case: a page of prose,
then a page containing an actual flowchart drawn with vector shapes
(rects + lines + arrows), then a page with more text referencing it.
This lets us validate that ingest.py correctly separates text blocks
from the vector-drawn diagram without any vision-LLM call.
"""
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas
from reportlab.lib.units import inch

OUT = "/home/claude/multimodal-rag/data/uploads/test_doc.pdf"

c = canvas.Canvas(OUT, pagesize=letter)
width, height = letter

# ---- Page 1: plain text ----
c.setFont("Helvetica-Bold", 16)
c.drawString(72, height - 72, "Refund Policy Overview")
c.setFont("Helvetica", 11)
text_lines = [
    "This document describes the refund approval process used by the finance team.",
    "All refund requests must be submitted within 30 days of purchase. Requests are",
    "reviewed by a finance analyst, who checks the order value against the approval",
    "threshold. Requests under $200 are auto-approved. Requests at or above $200",
    "require manager sign-off before the refund can be issued. See the process",
    "flowchart on the next page for the exact decision sequence.",
]
y = height - 110
for line in text_lines:
    c.drawString(72, y, line)
    y -= 18
c.showPage()

# ---- Page 2: a vector-drawn flowchart (boxes + lines, no embedded image) ----
c.setFont("Helvetica-Bold", 14)
c.drawString(72, height - 72, "Figure 1: Refund Approval Flowchart")

def box(x, y, w, h, label):
    c.rect(x, y, w, h, stroke=1, fill=0)
    c.setFont("Helvetica", 9)
    c.drawCentredString(x + w / 2, y + h / 2 - 4, label)

def arrow(x1, y1, x2, y2):
    c.line(x1, y1, x2, y2)
    c.line(x2, y2, x2 - 5, y2 + 5)
    c.line(x2, y2, x2 + 5, y2 + 5)

box(250, 650, 140, 40, "Refund Requested")
arrow(320, 650, 320, 610)
box(250, 570, 140, 40, "Analyst Review")
arrow(320, 570, 320, 530)
box(220, 480, 200, 50, "Order value >= $200?")
arrow(220, 505, 130, 505)
c.setFont("Helvetica", 8)
c.drawString(140, 515, "No")
box(60, 480, 110, 40, "Auto-Approve")
arrow(420, 505, 480, 505)
c.drawString(430, 515, "Yes")
box(440, 480, 150, 40, "Manager Sign-off")
arrow(515, 480, 515, 440)
box(440, 390, 150, 40, "Refund Issued")
arrow(115, 480, 115, 440)
arrow(115, 440, 440, 410)

c.showPage()

# ---- Page 3: more text referencing the diagram ----
c.setFont("Helvetica-Bold", 14)
c.drawString(72, height - 72, "Escalation Policy")
c.setFont("Helvetica", 11)
text_lines2 = [
    "If a manager rejects a refund request above the threshold, the requester may",
    "escalate to the finance director within 5 business days. Escalated requests",
    "bypass the analyst review step shown in Figure 1 and go directly to a director-",
    "level decision. Director decisions are final and are logged in the finance system",
    "of record for audit purposes.",
]
y = height - 110
for line in text_lines2:
    c.drawString(72, y, line)
    y -= 18

c.showPage()
c.save()
print(f"Wrote {OUT}")
