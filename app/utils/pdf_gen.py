"""
Al-Muhandis – PDF Generator
Generates printable PDF documents using ReportLab.
Usage: from app.utils.pdf_gen import generate_fee_receipt, generate_salary_pdf
"""
from io import BytesIO
from datetime import datetime


def _get_rl():
    """Lazy-import ReportLab so the app doesn't crash if it's not installed."""
    try:
        from reportlab.lib.pagesizes import A4
        from reportlab.lib.units import cm
        from reportlab.lib import colors
        from reportlab.platypus import (SimpleDocTemplate, Table, TableStyle,
                                         Paragraph, Spacer)
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.pdfbase import pdfmetrics
        from reportlab.pdfbase.ttfonts import TTFont
        return True
    except ImportError:
        return False


def generate_fee_receipt(installment) -> bytes | None:
    """
    Generate a PDF receipt for a paid fee installment.
    Returns bytes or None if ReportLab unavailable.
    """
    if not _get_rl():
        return None

    from reportlab.lib.pagesizes import A4
    from reportlab.lib.units import cm
    from reportlab.lib import colors
    from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle

    buf = BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4,
                             rightMargin=2*cm, leftMargin=2*cm,
                             topMargin=2*cm, bottomMargin=2*cm)

    styles   = getSampleStyleSheet()
    elements = []

    # Title
    title_style = ParagraphStyle('title', fontSize=18, fontName='Helvetica-Bold',
                                  spaceAfter=12, alignment=1)
    elements.append(Paragraph("Al-Muhandis School — Fee Receipt", title_style))
    elements.append(Paragraph("نظام المهندس — إيصال رسوم دراسية", title_style))
    elements.append(Spacer(1, 0.5*cm))

    # Receipt data table
    student = installment.fee_record.student
    data = [
        ['Receipt No', installment.receipt_no or '—'],
        ['Student',    student.full_name],
        ['Student ID', student.student_id],
        ['Fee Type',   installment.fee_record.fee_type.name],
        ['Installment', f"#{installment.installment_no}"],
        ['Amount',     f"{float(installment.amount):,.2f} IQD"],
        ['Paid Date',  installment.paid_date.strftime('%Y-%m-%d') if installment.paid_date else '—'],
        ['Status',     'PAID ✓'],
    ]

    tbl = Table(data, colWidths=[5*cm, 10*cm])
    tbl.setStyle(TableStyle([
        ('BACKGROUND',  (0, 0), (0, -1), colors.HexColor('#1a3a5c')),
        ('TEXTCOLOR',   (0, 0), (0, -1), colors.white),
        ('FONTNAME',    (0, 0), (-1, -1), 'Helvetica'),
        ('FONTSIZE',    (0, 0), (-1, -1), 11),
        ('FONTNAME',    (0, 0), (0, -1), 'Helvetica-Bold'),
        ('ROWBACKGROUNDS', (1, 0), (-1, -1), [colors.white, colors.HexColor('#f8fbff')]),
        ('GRID',        (0, 0), (-1, -1), 0.5, colors.HexColor('#dde3ec')),
        ('TOPPADDING',  (0, 0), (-1, -1), 8),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
        ('LEFTPADDING', (0, 0), (-1, -1), 12),
    ]))
    elements.append(tbl)
    elements.append(Spacer(1, 1*cm))

    # Footer
    footer_style = ParagraphStyle('footer', fontSize=9, textColor=colors.HexColor('#9aabb8'),
                                   alignment=1)
    elements.append(Paragraph(
        f"Generated: {datetime.utcnow().strftime('%Y-%m-%d %H:%M')} UTC | Al-Muhandis System",
        footer_style
    ))

    doc.build(elements)
    return buf.getvalue()


def generate_salary_pdf(record) -> bytes | None:
    """
    Generate a PDF salary slip.
    Returns bytes or None if ReportLab unavailable.
    """
    if not _get_rl():
        return None

    from reportlab.lib.pagesizes import A4
    from reportlab.lib.units import cm
    from reportlab.lib import colors
    from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle

    ARABIC_MONTHS = ['', 'January', 'February', 'March', 'April', 'May', 'June',
                     'July', 'August', 'September', 'October', 'November', 'December']

    buf = BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4,
                             rightMargin=2*cm, leftMargin=2*cm,
                             topMargin=2*cm, bottomMargin=2*cm)

    styles   = getSampleStyleSheet()
    elements = []

    title_s = ParagraphStyle('title', fontSize=16, fontName='Helvetica-Bold',
                               spaceAfter=4, alignment=1)
    sub_s   = ParagraphStyle('sub',   fontSize=11, spaceAfter=16, alignment=1,
                               textColor=colors.HexColor('#6b7a8d'))

    elements.append(Paragraph("Al-Muhandis School — Salary Slip", title_s))
    elements.append(Paragraph(
        f"{ARABIC_MONTHS[record.month]} {record.year}", sub_s))

    # Employee info
    emp = record.employee
    emp_data = [
        ['Employee',   emp.full_name],
        ['Employee ID', emp.employee_id],
        ['Job Title',  emp.job_title],
        ['Department', emp.department or '—'],
    ]
    emp_tbl = Table(emp_data, colWidths=[5*cm, 10*cm])
    emp_tbl.setStyle(TableStyle([
        ('BACKGROUND',  (0,0),(0,-1), colors.HexColor('#0f2540')),
        ('TEXTCOLOR',   (0,0),(0,-1), colors.white),
        ('FONTNAME',    (0,0),(-1,-1), 'Helvetica'),
        ('FONTSIZE',    (0,0),(-1,-1), 10),
        ('FONTNAME',    (0,0),(0,-1), 'Helvetica-Bold'),
        ('ROWBACKGROUNDS',(1,0),(-1,-1),[colors.white, colors.HexColor('#f8fbff')]),
        ('GRID',        (0,0),(-1,-1), 0.5, colors.HexColor('#dde3ec')),
        ('TOPPADDING',  (0,0),(-1,-1), 7),
        ('BOTTOMPADDING',(0,0),(-1,-1), 7),
        ('LEFTPADDING', (0,0),(-1,-1), 10),
    ]))
    elements.append(emp_tbl)
    elements.append(Spacer(1, 0.6*cm))

    # Salary breakdown
    sal_data = [
        ['Component', 'Amount (IQD)'],
        ['Base Salary',  f"{float(record.base_salary):,.2f}"],
        ['Allowances',  f"+{float(record.allowances):,.2f}"],
        ['Deductions',  f"-{float(record.deductions):,.2f}"],
        ['NET SALARY',  f"{float(record.net_salary):,.2f}"],
    ]
    sal_tbl = Table(sal_data, colWidths=[8*cm, 7*cm])
    sal_tbl.setStyle(TableStyle([
        ('BACKGROUND',  (0,0),(-1,0), colors.HexColor('#1a3a5c')),
        ('TEXTCOLOR',   (0,0),(-1,0), colors.white),
        ('FONTNAME',    (0,0),(-1,0), 'Helvetica-Bold'),
        ('FONTNAME',    (0,1),(-1,-2), 'Helvetica'),
        ('FONTNAME',    (0,-1),(-1,-1), 'Helvetica-Bold'),
        ('FONTSIZE',    (0,0),(-1,-1), 11),
        ('FONTSIZE',    (0,-1),(-1,-1), 13),
        ('BACKGROUND',  (0,-1),(-1,-1), colors.HexColor('#e8f8f0')),
        ('TEXTCOLOR',   (0,-1),(-1,-1), colors.HexColor('#1aab6d')),
        ('ROWBACKGROUNDS',(0,1),(-1,-2),[colors.white, colors.HexColor('#f8fbff')]),
        ('GRID',        (0,0),(-1,-1), 0.5, colors.HexColor('#dde3ec')),
        ('ALIGN',       (1,0),(-1,-1), 'RIGHT'),
        ('TOPPADDING',  (0,0),(-1,-1), 9),
        ('BOTTOMPADDING',(0,0),(-1,-1), 9),
        ('LEFTPADDING', (0,0),(-1,-1), 12),
        ('RIGHTPADDING',(0,0),(-1,-1), 12),
    ]))
    elements.append(sal_tbl)
    elements.append(Spacer(1, 0.8*cm))

    # Status + date
    status_s = ParagraphStyle('status', fontSize=10, alignment=1,
                               textColor=colors.HexColor('#9aabb8'))
    paid_txt = f"Status: {'PAID' if record.status=='paid' else 'PENDING'}"
    if record.paid_date:
        paid_txt += f"  |  Paid: {record.paid_date.strftime('%Y-%m-%d')}"
    elements.append(Paragraph(paid_txt, status_s))
    elements.append(Paragraph(
        f"Generated: {datetime.utcnow().strftime('%Y-%m-%d %H:%M')} UTC | Al-Muhandis System",
        status_s))

    doc.build(elements)
    return buf.getvalue()
