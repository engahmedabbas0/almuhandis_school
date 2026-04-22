"""Al-Muhandis – Fees Blueprint"""
from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user
from datetime import date, datetime as dt
from sqlalchemy import func

from app.models import (db, FeeRecord, FeeInstallment, FeeType, Student, AcademicYear)
from app.utils.decorators import permission_required
from app.utils.helpers import generate_receipt_no

fees_bp = Blueprint('fees', __name__, template_folder='../../templates/fees')


@fees_bp.route('/')
@login_required
@permission_required('manage_fees')
def index():
    page      = request.args.get('page', 1, type=int)
    search    = request.args.get('q', '')
    query     = FeeRecord.query.join(Student)
    if search:
        query = query.filter(Student.full_name.ilike(f'%{search}%') |
                             Student.student_id.ilike(f'%{search}%'))
    records   = query.order_by(FeeRecord.created_at.desc())\
                     .paginate(page=page, per_page=20, error_out=False)
    fee_types = FeeType.query.all()
    years     = AcademicYear.query.order_by(AcademicYear.start_date.desc()).all()
    return render_template('fees/index.html',
                           records=records, fee_types=fee_types,
                           years=years, search=search)


@fees_bp.route('/create', methods=['GET', 'POST'])
@login_required
@permission_required('manage_fees')
def create():
    students  = Student.query.filter_by(status='active').all()
    fee_types = FeeType.query.all()
    years     = AcademicYear.query.order_by(AcademicYear.start_date.desc()).all()

    if request.method == 'POST':
        record = FeeRecord(
            student_id       = request.form.get('student_id', type=int),
            fee_type_id      = request.form.get('fee_type_id', type=int),
            academic_year_id = request.form.get('academic_year_id', type=int),
            total_amount     = float(request.form.get('total_amount', 0)),
            discount         = float(request.form.get('discount', 0) or 0),
            notes            = request.form.get('notes', '').strip(),
        )
        db.session.add(record)
        db.session.flush()

        # Build installments
        num_inst = int(request.form.get('num_installments', 1))
        net      = record.net_amount
        each     = round(net / num_inst, 2)
        for i in range(1, num_inst + 1):
            due_str = request.form.get(f'due_date_{i}')
            due     = dt.strptime(due_str, '%Y-%m-%d').date() if due_str else date.today()
            inst = FeeInstallment(
                fee_record_id  = record.id,
                installment_no = i,
                amount         = each,
                due_date       = due,
            )
            db.session.add(inst)

        db.session.commit()
        flash('تم إنشاء سجل الرسوم بنجاح.', 'success')
        return redirect(url_for('fees.index'))

    return render_template('fees/form.html',
                           students=students, fee_types=fee_types, years=years)


@fees_bp.route('/pay/<int:inst_id>', methods=['POST'])
@login_required
@permission_required('record_payments')
def pay_installment(inst_id):
    inst = FeeInstallment.query.get_or_404(inst_id)
    inst.status       = 'paid'
    inst.paid_date    = date.today()
    inst.receipt_no   = generate_receipt_no()
    inst.collected_by = current_user.id
    db.session.commit()
    flash(f'تم تسجيل الدفعة. رقم الإيصال: {inst.receipt_no}', 'success')
    return redirect(request.referrer or url_for('fees.index'))


@fees_bp.route('/fee-types', methods=['GET', 'POST'])
@login_required
@permission_required('manage_fees')
def fee_types():
    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        if name:
            ft = FeeType(name=name,
                         description=request.form.get('description', '').strip())
            db.session.add(ft)
            db.session.commit()
            flash('تم إضافة نوع الرسوم.', 'success')
        return redirect(url_for('fees.fee_types'))
    types = FeeType.query.all()
    return render_template('fees/fee_types.html', types=types)
