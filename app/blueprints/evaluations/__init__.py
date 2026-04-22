"""
Al-Muhandis – Employee Evaluations Blueprint
"""
from flask import (Blueprint, render_template, redirect, url_for, flash, request)
from flask_login import login_required, current_user
from decimal import Decimal
from app.models import db, EmployeeEvaluation, Employee
from app.utils.decorators import permission_required

evaluations_bp = Blueprint('evaluations', __name__,
                             template_folder='../../templates/evaluations')


@evaluations_bp.route('/')
@login_required
@permission_required('manage_employees')
def index():
    page  = request.args.get('page', 1, type=int)
    evals = (EmployeeEvaluation.query
             .join(Employee)
             .order_by(EmployeeEvaluation.created_at.desc())
             .paginate(page=page, per_page=20))
    return render_template('evaluations/index.html', evals=evals)


@evaluations_bp.route('/create', methods=['GET', 'POST'])
@login_required
@permission_required('manage_employees')
def create():
    employees = Employee.query.filter_by(status='active').order_by(Employee.full_name).all()
    if request.method == 'POST':
        perf  = int(request.form.get('performance', 5))
        disc  = int(request.form.get('discipline', 5))
        att   = int(request.form.get('attendance_score', 5))
        final = Decimal(str(round((perf + disc + att) / 3, 2)))

        ev = EmployeeEvaluation(
            employee_id      = request.form.get('employee_id', type=int),
            evaluator_id     = current_user.id,
            period           = request.form.get('period', '').strip(),
            performance      = perf,
            discipline       = disc,
            attendance_score = att,
            final_score      = final,
            notes            = request.form.get('notes', '').strip(),
        )
        db.session.add(ev)
        db.session.commit()
        flash('تم حفظ التقييم.', 'success')
        return redirect(url_for('evaluations.index'))
    return render_template('evaluations/form.html', employees=employees, record=None)


@evaluations_bp.route('/<int:ev_id>/edit', methods=['GET', 'POST'])
@login_required
@permission_required('manage_employees')
def edit(ev_id):
    ev        = EmployeeEvaluation.query.get_or_404(ev_id)
    employees = Employee.query.filter_by(status='active').order_by(Employee.full_name).all()
    if request.method == 'POST':
        perf  = int(request.form.get('performance', ev.performance))
        disc  = int(request.form.get('discipline', ev.discipline))
        att   = int(request.form.get('attendance_score', ev.attendance_score))
        ev.performance      = perf
        ev.discipline       = disc
        ev.attendance_score = att
        ev.final_score      = Decimal(str(round((perf + disc + att) / 3, 2)))
        ev.notes            = request.form.get('notes', '').strip()
        ev.period           = request.form.get('period', ev.period).strip()
        db.session.commit()
        flash('تم تحديث التقييم.', 'success')
        return redirect(url_for('evaluations.index'))
    return render_template('evaluations/form.html', employees=employees, record=ev)


@evaluations_bp.route('/<int:ev_id>/delete', methods=['POST'])
@login_required
@permission_required('manage_employees')
def delete(ev_id):
    ev = EmployeeEvaluation.query.get_or_404(ev_id)
    db.session.delete(ev)
    db.session.commit()
    flash('تم حذف التقييم.', 'success')
    return redirect(url_for('evaluations.index'))
