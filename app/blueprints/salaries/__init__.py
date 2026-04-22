"""
Al-Muhandis – Salary System Blueprint
Handles: Monthly salary processing, allowances, deductions, net salary, pay slips
"""
from flask import (Blueprint, render_template, redirect, url_for,
                   flash, request, jsonify, make_response)
from flask_login import login_required, current_user
from sqlalchemy import func, and_
from datetime import date, datetime as dt
from decimal import Decimal

from app.models import db, SalaryRecord, Employee
from app.utils.decorators import permission_required

salaries_bp = Blueprint('salaries', __name__,
                         template_folder='../../templates/salaries')

ARABIC_MONTHS = [
    '', 'يناير', 'فبراير', 'مارس', 'أبريل', 'مايو', 'يونيو',
    'يوليو', 'أغسطس', 'سبتمبر', 'أكتوبر', 'نوفمبر', 'ديسمبر'
]


# ─────────────────────────────────────────────────────────────────────────────
#  LIST
# ─────────────────────────────────────────────────────────────────────────────

@salaries_bp.route('/')
@login_required
@permission_required('manage_salaries')
def index():
    today = date.today()
    month = request.args.get('month', today.month, type=int)
    year  = request.args.get('year',  today.year,  type=int)

    records = (SalaryRecord.query
               .filter_by(month=month, year=year)
               .join(Employee)
               .order_by(Employee.full_name)
               .all())

    # Totals
    total_net  = sum(float(r.net_salary)  for r in records)
    total_paid = sum(float(r.net_salary)  for r in records if r.status == 'paid')

    # Employees without salary this month
    paid_emp_ids = {r.employee_id for r in records}
    unpaid_employees = (Employee.query
                        .filter_by(status='active')
                        .filter(Employee.id.notin_(paid_emp_ids))
                        .all())

    return render_template('salaries/index.html',
                           records=records,
                           total_net=total_net,
                           total_paid=total_paid,
                           unpaid_employees=unpaid_employees,
                           month=month, year=year,
                           arabic_months=ARABIC_MONTHS)


# ─────────────────────────────────────────────────────────────────────────────
#  GENERATE ALL SALARIES FOR A MONTH
# ─────────────────────────────────────────────────────────────────────────────

@salaries_bp.route('/generate', methods=['POST'])
@login_required
@permission_required('manage_salaries')
def generate_month():
    month = request.form.get('month', type=int)
    year  = request.form.get('year',  type=int)

    if not month or not year:
        flash('يرجى تحديد الشهر والسنة.', 'danger')
        return redirect(url_for('salaries.index'))

    employees = Employee.query.filter_by(status='active').all()
    created = 0

    for emp in employees:
        exists = SalaryRecord.query.filter_by(
            employee_id=emp.id, month=month, year=year).first()
        if not exists:
            net = float(emp.base_salary)
            rec = SalaryRecord(
                employee_id = emp.id,
                month       = month,
                year        = year,
                base_salary = emp.base_salary,
                allowances  = Decimal('0'),
                deductions  = Decimal('0'),
                net_salary  = Decimal(str(net)),
                status      = 'pending',
                created_by  = current_user.id,
            )
            db.session.add(rec)
            created += 1

    db.session.commit()
    flash(f'تم توليد {created} سجل راتب لشهر {ARABIC_MONTHS[month]} {year}.', 'success')
    return redirect(url_for('salaries.index', month=month, year=year))


# ─────────────────────────────────────────────────────────────────────────────
#  CREATE / EDIT SINGLE RECORD
# ─────────────────────────────────────────────────────────────────────────────

@salaries_bp.route('/create', methods=['GET', 'POST'])
@login_required
@permission_required('manage_salaries')
def create():
    employees = Employee.query.filter_by(status='active').order_by(Employee.full_name).all()
    today = date.today()

    if request.method == 'POST':
        emp_id     = request.form.get('employee_id', type=int)
        month      = request.form.get('month', type=int)
        year       = request.form.get('year', type=int)
        allowances = Decimal(request.form.get('allowances', '0') or '0')
        deductions = Decimal(request.form.get('deductions', '0') or '0')
        notes      = request.form.get('notes', '').strip()

        # Check duplicate
        if SalaryRecord.query.filter_by(employee_id=emp_id, month=month, year=year).first():
            flash('يوجد سجل راتب لهذا الموظف في هذا الشهر بالفعل.', 'danger')
            return render_template('salaries/form.html',
                                   employees=employees, today=today,
                                   arabic_months=ARABIC_MONTHS)

        emp = Employee.query.get_or_404(emp_id)
        base   = Decimal(str(emp.base_salary))
        net    = base + allowances - deductions

        rec = SalaryRecord(
            employee_id = emp_id,
            month       = month,
            year        = year,
            base_salary = base,
            allowances  = allowances,
            deductions  = deductions,
            net_salary  = net,
            notes       = notes,
            created_by  = current_user.id,
        )
        db.session.add(rec)
        db.session.commit()
        flash('تم إنشاء سجل الراتب.', 'success')
        return redirect(url_for('salaries.index', month=month, year=year))

    return render_template('salaries/form.html',
                           employees=employees, today=today,
                           arabic_months=ARABIC_MONTHS, record=None)


@salaries_bp.route('/<int:rec_id>/edit', methods=['GET', 'POST'])
@login_required
@permission_required('manage_salaries')
def edit(rec_id):
    record    = SalaryRecord.query.get_or_404(rec_id)
    employees = Employee.query.filter_by(status='active').order_by(Employee.full_name).all()
    today     = date.today()

    if request.method == 'POST':
        allowances = Decimal(request.form.get('allowances', '0') or '0')
        deductions = Decimal(request.form.get('deductions', '0') or '0')
        record.allowances = allowances
        record.deductions = deductions
        record.net_salary = record.base_salary + allowances - deductions
        record.notes      = request.form.get('notes', '').strip()
        db.session.commit()
        flash('تم تحديث سجل الراتب.', 'success')
        return redirect(url_for('salaries.index',
                                month=record.month, year=record.year))

    return render_template('salaries/form.html',
                           record=record, employees=employees,
                           today=today, arabic_months=ARABIC_MONTHS)


# ─────────────────────────────────────────────────────────────────────────────
#  MARK AS PAID
# ─────────────────────────────────────────────────────────────────────────────

@salaries_bp.route('/<int:rec_id>/pay', methods=['POST'])
@login_required
@permission_required('manage_salaries')
def mark_paid(rec_id):
    record = SalaryRecord.query.get_or_404(rec_id)
    record.status    = 'paid'
    record.paid_date = date.today()
    db.session.commit()
    flash(f'تم تسجيل صرف راتب {record.employee.full_name}.', 'success')
    return redirect(url_for('salaries.index',
                             month=record.month, year=record.year))


@salaries_bp.route('/pay-all', methods=['POST'])
@login_required
@permission_required('manage_salaries')
def pay_all():
    month = request.form.get('month', type=int)
    year  = request.form.get('year',  type=int)
    records = SalaryRecord.query.filter_by(month=month, year=year,
                                            status='pending').all()
    for r in records:
        r.status    = 'paid'
        r.paid_date = date.today()
    db.session.commit()
    flash(f'تم صرف {len(records)} راتب دفعة واحدة.', 'success')
    return redirect(url_for('salaries.index', month=month, year=year))


# ─────────────────────────────────────────────────────────────────────────────
#  DELETE
# ─────────────────────────────────────────────────────────────────────────────

@salaries_bp.route('/<int:rec_id>/delete', methods=['POST'])
@login_required
@permission_required('manage_salaries')
def delete(rec_id):
    record = SalaryRecord.query.get_or_404(rec_id)
    month, year = record.month, record.year
    db.session.delete(record)
    db.session.commit()
    flash('تم حذف سجل الراتب.', 'success')
    return redirect(url_for('salaries.index', month=month, year=year))


# ─────────────────────────────────────────────────────────────────────────────
#  SALARY SLIP (HTML printable)
# ─────────────────────────────────────────────────────────────────────────────

@salaries_bp.route('/<int:rec_id>/slip')
@login_required
@permission_required('manage_salaries')
def slip(rec_id):
    record = SalaryRecord.query.get_or_404(rec_id)
    return render_template('salaries/slip.html',
                           record=record,
                           arabic_months=ARABIC_MONTHS)


# ─────────────────────────────────────────────────────────────────────────────
#  EMPLOYEE SALARY HISTORY
# ─────────────────────────────────────────────────────────────────────────────

@salaries_bp.route('/employee/<int:emp_id>')
@login_required
@permission_required('manage_salaries')
def employee_history(emp_id):
    employee = Employee.query.get_or_404(emp_id)
    records  = (SalaryRecord.query
                .filter_by(employee_id=emp_id)
                .order_by(SalaryRecord.year.desc(), SalaryRecord.month.desc())
                .all())
    total_paid = sum(float(r.net_salary) for r in records if r.status == 'paid')
    return render_template('salaries/employee_history.html',
                           employee=employee, records=records,
                           total_paid=total_paid,
                           arabic_months=ARABIC_MONTHS)


# ─────────────────────────────────────────────────────────────────────────────
#  API: get employee base salary for JS auto-fill
# ─────────────────────────────────────────────────────────────────────────────

@salaries_bp.route('/api/employee/<int:emp_id>/salary')
@login_required
def api_emp_salary(emp_id):
    emp = Employee.query.get_or_404(emp_id)
    return jsonify({'base_salary': float(emp.base_salary),
                    'name': emp.full_name})


# ─────────────────────────────────────────────────────────────────────────────
#  PDF SALARY SLIP (downloadable)
# ─────────────────────────────────────────────────────────────────────────────

@salaries_bp.route('/<int:rec_id>/slip/pdf')
@login_required
@permission_required('manage_salaries')
def slip_pdf(rec_id):
    from flask import Response
    from app.utils.pdf_gen import generate_salary_pdf
    record = SalaryRecord.query.get_or_404(rec_id)
    pdf_bytes = generate_salary_pdf(record)
    if not pdf_bytes:
        flash('مكتبة PDF غير متاحة — استخدم نسخة الطباعة HTML.', 'warning')
        return redirect(url_for('salaries.slip', rec_id=rec_id))
    fname = f"salary_{record.employee.employee_id}_{record.year}_{record.month:02d}.pdf"
    return Response(
        pdf_bytes,
        mimetype='application/pdf',
        headers={'Content-Disposition': f'attachment; filename={fname}'}
    )


# ─────────────────────────────────────────────────────────────────────────────
#  EXCEL EXPORT — salary month
# ─────────────────────────────────────────────────────────────────────────────

@salaries_bp.route('/export/excel')
@login_required
@permission_required('manage_salaries')
def export_excel():
    from flask import Response
    from app.utils.excel_export import export_salary_month
    month = request.args.get('month', date.today().month, type=int)
    year  = request.args.get('year',  date.today().year,  type=int)
    records = (SalaryRecord.query
               .filter_by(month=month, year=year)
               .join(Employee).order_by(Employee.full_name).all())
    data = export_salary_month(records, month, year)
    if not data:
        flash('مكتبة Excel غير متاحة.', 'warning')
        return redirect(url_for('salaries.index', month=month, year=year))
    fname = f"salaries_{year}_{month:02d}.xlsx"
    return Response(
        data,
        mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
        headers={'Content-Disposition': f'attachment; filename={fname}'}
    )
