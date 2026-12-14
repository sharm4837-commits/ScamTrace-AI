import io
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle


def reference_no(complaint_id, created_at):
    return "ST-%s-%05d" % (created_at[:4], complaint_id)


def build_pdf(c):
    """c is a dict with the complaint fields. Returns PDF bytes."""
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, leftMargin=20 * mm, rightMargin=20 * mm,
                            topMargin=18 * mm, bottomMargin=18 * mm,
                            title="Cyber fraud complaint summary")
    ss = getSampleStyleSheet()
    h1 = ParagraphStyle("h1", parent=ss["Title"], fontSize=18, textColor=colors.HexColor("#1b1d5c"), spaceAfter=4)
    h2 = ParagraphStyle("h2", parent=ss["Heading2"], fontSize=12, textColor=colors.HexColor("#1b1d5c"), spaceBefore=12, spaceAfter=4)
    body = ParagraphStyle("body", parent=ss["BodyText"], fontSize=10.5, leading=14)
    small = ParagraphStyle("small", parent=body, fontSize=8.5, textColor=colors.HexColor("#555555"))

    def row(label, value):
        return [Paragraph("<b>%s</b>" % escape(label), body), Paragraph(escape(str(value or "-")), body)]

    ref = reference_no(c["id"], c["created_at"])
    story = [
        Paragraph("Online Shopping Fraud - Complaint Summary", h1),
        Paragraph("Prepared with ScamTrace AI to help file a report on the National Cyber Crime Reporting Portal (cybercrime.gov.in) and with the bank / payment app. Helpline: 1930.", small),
        Spacer(1, 6),
        Paragraph("Summary reference: %s &nbsp;&nbsp; Date prepared: %s" % (escape(ref), escape(c["created_at"][:10])), body),
    ]

    story.append(Paragraph("1. Complainant", h2))
    t = Table([row("Name", c["victim_name"])], colWidths=[45 * mm, 125 * mm])
    story.append(t)

    story.append(Paragraph("2. Suspected fraudulent website / seller", h2))
    t = Table([
        row("Website link", c["website_url"]),
        row("Seller contact (WhatsApp number / UPI ID)", c["seller_contact"]),
    ], colWidths=[55 * mm, 115 * mm])
    story.append(t)

    story.append(Paragraph("3. Payment details", h2))
    t = Table([
        row("Total amount lost (INR)", "%.2f" % c["amount"]),
        row("Date of payment", c["payment_date"]),
        row("Payment app / bank", c["payment_app"]),
        row("UTR / transaction ID", c["utr"]),
    ], colWidths=[55 * mm, 115 * mm])
    story.append(t)

    story.append(Paragraph("4. What happened", h2))
    for para in (c["description"] or "").split("\n"):
        if para.strip():
            story.append(Paragraph(escape(para.strip()), body))

    story.append(Paragraph("5. Evidence to keep and attach", h2))
    for item in ["Screenshots of the Instagram advertisement and the website",
                 "Full WhatsApp chat (screenshots or exported chat)",
                 "Payment screenshots showing the UTR / transaction ID",
                 "Bank or payment app statement for the transaction dates"]:
        story.append(Paragraph("&bull; " + escape(item), body))

    story.append(Paragraph("6. Next steps", h2))
    for i, item in enumerate([
        "Call 1930 immediately (the sooner, the better the chance of freezing the money).",
        "Report at cybercrime.gov.in and note the acknowledgement number.",
        "Inform your bank / payment app and ask them to raise a dispute.",
        "Do not pay any further amount to the seller.",
    ], 1):
        story.append(Paragraph("%d. %s" % (i, escape(item)), body))

    story.append(Spacer(1, 14))
    story.append(Paragraph(
        "This document is a summary prepared from details entered by the complainant. It is not an official police or court document, "
        "and it does not prove fraud. Recovery of money depends on the bank and the authorities.", small))
    doc.build(story)
    return buf.getvalue()