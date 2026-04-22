"""
Al-Muhandis – Excel Export Utility
Generates .xlsx files using openpyxl.
Usage: from app.utils.excel_export import export_students, export_salary_month
"""
from io import BytesIO
from datetime import datetime


# ─── Shared style helpers ────────────────────────────────────────────────────

def _wb():
    try:
        from openpyxl import Workbook
        from openpyxl.styles import (Font, PatternFill, Alignment,
                                      Border, Side, numbers)
        return Workbook()
    except ImportError:
        return None


def _header_style():
    from openpyxl.styles import Font, PatternFill, Alignment
    return {
        'font':      Font(bold=True, color='FFFFFF', size=11),
        'fill':      PatternFill('solid', fgColor='1A3A5C'),
        'alignment': Alignment(horizontal='center', vertical='center'),
    }


def _apply(cell, **kwargs):
    for k, v in kwargs.items():
        setattr(cell, k, v)


def _autowidth(ws, min_w=12, max_w=50):
    for col in ws.columns:
        w = max(len(str(c.value or '')) for c in col)
        ws.column_dimensions[col[0].column_letter].width = min(max_w, max(min_w, w + 2))


# ─── STUDENTS ────────────────────────────────────────────────────────────────

def export_students(students) -> bytes | None:
    """Export active students list to Excel. Returns bytes or None."""
    wb = _wb()
    if not wb:
        return None
    from openpyxl.styles import Font, PatternFill, Alignment

    ws = wb.active
    ws.title = 'Students'
    ws.sheet_view.rightToLeft = True

    headers = ['#', 'Student ID', 'Full Name', 'Gender', 'Date of Birth',
               'Grade/Section', 'Guardian', 'Guardian Phone', 'Status', 'Enrolled']
    hs = _header_style()
    for col, h in enumerate(headers, 1):
        cell = ws.cell(row=1, column=col, value=h)
        cell.font      = hs['font']
        cell.fill      = hs['fill']
        cell.alignment = hs['alignment']
    ws.row_dimensions[1].height = 22

    for i, s in enumerate(students, 1):
        section_txt = ''
        if s.section:
            section_txt = f"{s.section.grade.name} / {s.section.name}"
        row = [
            i,
            s.student_id,
            s.full_name,
            'Male' if s.gender == 'male' else 'Female',
            s.date_of_birth.strftime('%Y-%m-%d') if s.date_of_birth else '',
            section_txt,
            s.guardian_name or '',
            s.guardian_phone or '',
            s.status.title(),
            s.enrollment_date.strftime('%Y-%m-%d') if s.enrollment_date else '',
        ]
        for col, val in enumerate(row, 1):
            cell = ws.cell(row=i+1, column=col, value=val)
            cell.alignment = Alignment(vertical='center')
            if i % 2 == 0:
                cell.fill = PatternFill('solid', fgColor='F0F4F8')

    _autowidth(ws)
    buf = BytesIO()
    wb.save(buf)
    return buf.getvalue()


# ─── EMPLOYEES ───────────────────────────────────────────────────────────────

def export_employees(employees) -> bytes | None:
    wb = _wb()
    if not wb:
        return None
    from openpyxl.styles import Font, PatternFill, Alignment

    ws = wb.active
    ws.title = 'Employees'

    headers = ['#', 'Employee ID', 'Full Name', 'Job Title', 'Department',
               'Phone', 'Email', 'Base Salary (IQD)', 'Hire Date', 'Status']
    hs = _header_style()
    for col, h in enumerate(headers, 1):
        cell = ws.cell(row=1, column=col, value=h)
        cell.font = hs['font']; cell.fill = hs['fill']; cell.alignment = hs['alignment']
    ws.row_dimensions[1].height = 22

    for i, e in enumerate(employees, 1):
        row = [
            i, e.employee_id, e.full_name, e.job_title,
            e.department or '', e.phone or '', e.email or '',
            float(e.base_salary),
            e.hire_date.strftime('%Y-%m-%d') if e.hire_date else '',
            e.status.title(),
        ]
        for col, val in enumerate(row, 1):
            cell = ws.cell(row=i+1, column=col, value=val)
            cell.alignment = Alignment(vertical='center')
            if i % 2 == 0:
                cell.fill = PatternFill('solid', fgColor='F0F4F8')

    _autowidth(ws)
    buf = BytesIO()
    wb.save(buf)
    return buf.getvalue()


# ─── SALARY MONTH ────────────────────────────────────────────────────────────

def export_salary_month(records, month: int, year: int) -> bytes | None:
    wb = _wb()
    if not wb:
        return None
    from openpyxl.styles import Font, PatternFill, Alignment

    MONTHS = ['', 'January','February','March','April','May','June',
              'July','August','September','October','November','December']

    ws = wb.active
    ws.title = f'Salaries {MONTHS[month]} {year}'

    headers = ['#', 'Employee ID', 'Full Name', 'Job Title',
               'Base Salary', 'Allowances', 'Deductions', 'Net Salary',
               'Status', 'Paid Date']
    hs = _header_style()
    for col, h in enumerate(headers, 1):
        cell = ws.cell(row=1, column=col, value=h)
        cell.font = hs['font']; cell.fill = hs['fill']; cell.alignment = hs['alignment']
    ws.row_dimensions[1].height = 22

    total_net = 0
    for i, r in enumerate(records, 1):
        net = float(r.net_salary)
        total_net += net
        row = [
            i, r.employee.employee_id, r.employee.full_name, r.employee.job_title,
            float(r.base_salary), float(r.allowances), float(r.deductions), net,
            'Paid' if r.status == 'paid' else 'Pending',
            r.paid_date.strftime('%Y-%m-%d') if r.paid_date else '',
        ]
        for col, val in enumerate(row, 1):
            cell = ws.cell(row=i+1, column=col, value=val)
            cell.alignment = Alignment(vertical='center')
            if i % 2 == 0:
                cell.fill = PatternFill('solid', fgColor='F0F4F8')

    # Total row
    tr = len(records) + 2
    ws.cell(row=tr, column=3, value='TOTAL').font = Font(bold=True)
    total_cell = ws.cell(row=tr, column=8, value=total_net)
    total_cell.font = Font(bold=True, color='1AAB6D')
    total_cell.fill = PatternFill('solid', fgColor='E8F8F0')

    _autowidth(ws)
    buf = BytesIO()
    wb.save(buf)
    return buf.getvalue()


# ─── ATTENDANCE ───────────────────────────────────────────────────────────────

def export_attendance(rows, section_name: str, start: str, end: str) -> bytes | None:
    wb = _wb()
    if not wb:
        return None
    from openpyxl.styles import Font, PatternFill, Alignment

    ws = wb.active
    ws.title = 'Attendance'
    ws.cell(row=1, column=1, value=f'Attendance Report — {section_name} — {start} to {end}')
    ws.cell(row=1, column=1).font = Font(bold=True, size=13)
    ws.merge_cells('A1:G1')

    headers = ['#', 'Student ID', 'Full Name', 'Present', 'Absent', 'Late', 'Rate %']
    hs = _header_style()
    for col, h in enumerate(headers, 1):
        cell = ws.cell(row=2, column=col, value=h)
        cell.font = hs['font']; cell.fill = hs['fill']; cell.alignment = hs['alignment']

    for i, r in enumerate(rows, 1):
        row_data = [
            i, r['student'].student_id, r['student'].full_name,
            r['present'], r['absent'], r['late'], r['rate']
        ]
        for col, val in enumerate(row_data, 1):
            cell = ws.cell(row=i+2, column=col, value=val)
            cell.alignment = Alignment(vertical='center')
            if i % 2 == 0:
                cell.fill = PatternFill('solid', fgColor='F0F4F8')

    _autowidth(ws)
    buf = BytesIO()
    wb.save(buf)
    return buf.getvalue()


# ─── FINANCIAL SUMMARY ────────────────────────────────────────────────────────

def export_financial(revenues, expenses, year: int) -> bytes | None:
    wb = _wb()
    if not wb:
        return None
    from openpyxl.styles import Font, PatternFill, Alignment

    # Sheet 1: Revenues
    ws1 = wb.active
    ws1.title = 'Revenues'
    headers = ['Date', 'Category', 'Description', 'Amount (IQD)']
    hs = _header_style()
    for col, h in enumerate(headers, 1):
        cell = ws1.cell(row=1, column=col, value=h)
        cell.font = hs['font']; cell.fill = hs['fill']
    for i, r in enumerate(revenues, 1):
        ws1.cell(row=i+1, column=1, value=r.date.strftime('%Y-%m-%d'))
        ws1.cell(row=i+1, column=2, value=r.category.name)
        ws1.cell(row=i+1, column=3, value=r.description or '')
        ws1.cell(row=i+1, column=4, value=float(r.amount))
    _autowidth(ws1)

    # Sheet 2: Expenses
    ws2 = wb.create_sheet('Expenses')
    for col, h in enumerate(headers, 1):
        cell = ws2.cell(row=1, column=col, value=h)
        cell.font = hs['font']; cell.fill = PatternFill('solid', fgColor='B91C1C')
    for i, e in enumerate(expenses, 1):
        ws2.cell(row=i+1, column=1, value=e.date.strftime('%Y-%m-%d'))
        ws2.cell(row=i+1, column=2, value=e.category.name)
        ws2.cell(row=i+1, column=3, value=e.description or '')
        ws2.cell(row=i+1, column=4, value=float(e.amount))
    _autowidth(ws2)

    buf = BytesIO()
    wb.save(buf)
    return buf.getvalue()
