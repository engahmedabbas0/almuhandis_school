"""
Al-Muhandis – Reports Blueprint  (complete rewrite)
All report routes with real aggregated data.
"""
from flask import Blueprint, render_template, request
from flask_login import login_required
from sqlalchemy import func, extract
from datetime import date

from app.models import (db, Revenue, Expense, FeeInstallment, FeeRecord,
                         Student, Employee, StudentAttendance, ExamResult,
                         SalaryRecord, Section, Grade, RevenueCategory,
                         ExpenseCategory)
from app.utils.decorators import permission_required

reports_bp = Blueprint('reports', __name__,
                        template_folder='../../templates/reports')

ARABIC_MONTHS = ['', 'يناير', 'فبراير', 'مارس', 'أبريل', 'مايو', 'يونيو',
                 'يوليو', 'أغسطس', 'سبتمبر', 'أكتوبر', 'نوفمبر', 'ديسمبر']


# ── helpers ──────────────────────────────────────────────────────────────────
def _year_monthly(model, date_col, amount_col, year):
    rows = (db.session.query(
                extract('month', date_col).label('m'),
                func.coalesce(func.sum(amount_col), 0).label('t'))
            .filter(extract('year', date_col) == year)
            .group_by('m').all())
    return {int(r.m): float(r.t) for r in rows}


# ── MAIN DASHBOARD ────────────────────────────────────────────────────────────
@reports_bp.route('/')
@login_required
@permission_required('view_reports')
def index():
    today = date.today()
    year  = today.year

    # Students
    student_stats = {s: Student.query.filter_by(status=s).count()
                     for s in ('active', 'transferred', 'withdrawn', 'graduated')}

    # Employees
    emp_active = Employee.query.filter_by(status='active').count()

    # Financial year totals
    total_rev = float(db.session.query(
        func.coalesce(func.sum(Revenue.amount), 0))
        .filter(extract('year', Revenue.date) == year).scalar())
    total_exp = float(db.session.query(
        func.coalesce(func.sum(Expense.amount), 0))
        .filter(extract('year', Expense.date) == year).scalar())

    # Monthly chart data
    m_rev = _year_monthly(Revenue, Revenue.date, Revenue.amount, year)
    m_exp = _year_monthly(Expense, Expense.date, Expense.amount, year)
    chart_rev = [m_rev.get(i, 0) for i in range(1, 13)]
    chart_exp = [m_exp.get(i, 0) for i in range(1, 13)]

    # Fees collection
    total_fee_all  = float(db.session.query(
        func.coalesce(func.sum(FeeInstallment.amount), 0)).scalar())
    total_fee_paid = float(db.session.query(
        func.coalesce(func.sum(FeeInstallment.amount), 0))
        .filter_by(status='paid').scalar())
    fee_rate = round(total_fee_paid / total_fee_all * 100
                     if total_fee_all else 0, 1)

    # Today attendance
    present_today = StudentAttendance.query.filter_by(date=today, status='present').count()
    absent_today  = StudentAttendance.query.filter_by(date=today, status='absent').count()
    late_today    = StudentAttendance.query.filter_by(date=today, status='late').count()

    # Salary year total
    salary_year = float(db.session.query(
        func.coalesce(func.sum(SalaryRecord.net_salary), 0))
        .filter_by(year=year).scalar())

    return render_template('reports/index.html',
                           student_stats=student_stats,
                           emp_active=emp_active,
                           total_rev=total_rev, total_exp=total_exp,
                           balance=total_rev - total_exp,
                           chart_rev=chart_rev, chart_exp=chart_exp,
                           fee_rate=fee_rate,
                           total_fee_paid=total_fee_paid,
                           total_fee_all=total_fee_all,
                           present_today=present_today,
                           absent_today=absent_today,
                           late_today=late_today,
                           salary_year=salary_year,
                           year=year,
                           arabic_months=ARABIC_MONTHS)


# ── FINANCIAL ─────────────────────────────────────────────────────────────────
@reports_bp.route('/financial')
@login_required
@permission_required('view_reports')
def financial():
    year  = request.args.get('year', date.today().year, type=int)
    month = request.args.get('month', type=int)

    rev_q = db.session.query(
        func.coalesce(func.sum(Revenue.amount), 0)
    ).filter(extract('year', Revenue.date) == year)
    exp_q = db.session.query(
        func.coalesce(func.sum(Expense.amount), 0)
    ).filter(extract('year', Expense.date) == year)

    if month:
        rev_q = rev_q.filter(extract('month', Revenue.date) == month)
        exp_q = exp_q.filter(extract('month', Expense.date) == month)

    total_rev = float(rev_q.scalar())
    total_exp = float(exp_q.scalar())

    # Revenue breakdown by category
    rev_cats = (db.session.query(
        RevenueCategory.name,
        func.coalesce(func.sum(Revenue.amount), 0).label('total'))
        .join(Revenue, Revenue.category_id == RevenueCategory.id)
        .filter(extract('year', Revenue.date) == year)
        .group_by(RevenueCategory.name)
        .order_by(func.sum(Revenue.amount).desc()).all())

    # Expense breakdown by category
    exp_cats = (db.session.query(
        ExpenseCategory.name,
        func.coalesce(func.sum(Expense.amount), 0).label('total'))
        .join(Expense, Expense.category_id == ExpenseCategory.id)
        .filter(extract('year', Expense.date) == year)
        .group_by(ExpenseCategory.name)
        .order_by(func.sum(Expense.amount).desc()).all())

    # Monthly chart
    m_rev = _year_monthly(Revenue, Revenue.date, Revenue.amount, year)
    m_exp = _year_monthly(Expense, Expense.date, Expense.amount, year)
    chart_rev = [m_rev.get(i, 0) for i in range(1, 13)]
    chart_exp = [m_exp.get(i, 0) for i in range(1, 13)]

    return render_template('reports/financial.html',
                           total_rev=total_rev, total_exp=total_exp,
                           balance=total_rev - total_exp,
                           rev_cats=rev_cats, exp_cats=exp_cats,
                           chart_rev=chart_rev, chart_exp=chart_exp,
                           year=year, month=month,
                           arabic_months=ARABIC_MONTHS)


# ── STUDENTS ──────────────────────────────────────────────────────────────────
@reports_bp.route('/students')
@login_required
@permission_required('view_reports')
def students_report():
    stats = {s: Student.query.filter_by(status=s).count()
             for s in ('active', 'transferred', 'withdrawn', 'graduated')}

    # Per-section stats
    sections = (Section.query.join(Grade)
                .order_by(Grade.name, Section.name).all())
    section_data = []
    for sec in sections:
        active = sec.students.filter_by(status='active').count()
        section_data.append({
            'section': sec, 'active': active,
            'capacity': sec.capacity,
            'pct': round(active / sec.capacity * 100 if sec.capacity else 0, 1)
        })

    return render_template('reports/students.html',
                           stats=stats, section_data=section_data)


# ── FEES ──────────────────────────────────────────────────────────────────────
@reports_bp.route('/fees')
@login_required
@permission_required('view_reports')
def fees_report():
    total_all     = float(db.session.query(
        func.coalesce(func.sum(FeeInstallment.amount), 0)).scalar())
    total_paid    = float(db.session.query(
        func.coalesce(func.sum(FeeInstallment.amount), 0))
        .filter_by(status='paid').scalar())
    total_pending = float(db.session.query(
        func.coalesce(func.sum(FeeInstallment.amount), 0))
        .filter_by(status='pending').scalar())

    # Overdue: pending with past due_date
    from datetime import date as d
    overdue_q = (FeeInstallment.query
                 .filter_by(status='pending')
                 .filter(FeeInstallment.due_date < d.today())
                 .order_by(FeeInstallment.due_date))
    overdue_list  = overdue_q.limit(25).all()
    overdue_total = float(overdue_q.with_entities(
        func.coalesce(func.sum(FeeInstallment.amount), 0)).scalar())

    rate = round(total_paid / total_all * 100 if total_all else 0, 1)

    return render_template('reports/fees.html',
                           total_all=total_all,
                           total_paid=total_paid,
                           total_pending=total_pending,
                           overdue_total=overdue_total,
                           overdue_list=overdue_list,
                           rate=rate)


# ── ATTENDANCE ────────────────────────────────────────────────────────────────
@reports_bp.route('/attendance')
@login_required
@permission_required('view_reports')
def attendance_report():
    from datetime import datetime as dt
    start_str = request.args.get('start', date.today().replace(day=1).isoformat())
    end_str   = request.args.get('end',   date.today().isoformat())
    start_d   = dt.strptime(start_str, '%Y-%m-%d').date()
    end_d     = dt.strptime(end_str,   '%Y-%m-%d').date()
    section_id = request.args.get('section_id', type=int)

    sections = Section.query.join(Grade).order_by(Grade.name).all()
    rows = []
    if section_id:
        students = (Student.query.filter_by(
            section_id=section_id, status='active').all())
        for s in students:
            recs = (StudentAttendance.query
                    .filter_by(student_id=s.id)
                    .filter(StudentAttendance.date.between(start_d, end_d)).all())
            p = sum(1 for r in recs if r.status == 'present')
            a = sum(1 for r in recs if r.status == 'absent')
            l = sum(1 for r in recs if r.status == 'late')
            total = p + a + l
            rows.append({'student': s, 'present': p, 'absent': a,
                         'late': l, 'total': total,
                         'rate': round((p + l) / total * 100 if total else 0, 1)})
        rows.sort(key=lambda x: x['rate'], reverse=True)

    return render_template('reports/attendance.html',
                           rows=rows, sections=sections,
                           section_id=section_id,
                           start=start_str, end=end_str)


# ── SALARY ────────────────────────────────────────────────────────────────────
@reports_bp.route('/salaries')
@login_required
@permission_required('view_reports')
def salary_report():
    year  = request.args.get('year', date.today().year, type=int)

    rows = (db.session.query(
        Employee.full_name, Employee.job_title,
        func.count(SalaryRecord.id).label('months'),
        func.coalesce(func.sum(SalaryRecord.net_salary), 0).label('total'))
        .join(SalaryRecord, SalaryRecord.employee_id == Employee.id)
        .filter(SalaryRecord.year == year)
        .group_by(Employee.full_name, Employee.job_title)
        .order_by(func.sum(SalaryRecord.net_salary).desc()).all())

    grand_total = float(db.session.query(
        func.coalesce(func.sum(SalaryRecord.net_salary), 0))
        .filter_by(year=year).scalar())

    return render_template('reports/salary.html',
                           rows=rows, year=year,
                           grand_total=grand_total)
