from reportlab.platypus import SimpleDocTemplate, Paragraph

def generate_pdf(name, risk):
    doc = SimpleDocTemplate("report.pdf")
    content = []

    content.append(Paragraph(f"Name: {name}"))
    content.append(Paragraph(f"Risk: {risk}%"))

    doc.build(content)