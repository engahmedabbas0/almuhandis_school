"""Al-Muhandis – Attendance Blueprint"""
from flask import Blueprint, render_template, redirect, url_for, flash, request, jsonify
from flask_login import login_required, current_user
from datetime import date, datetime as dt
from app.models import db, StudentAttendance, Student, Section, Employee, EmployeeAttendance
from app.utils.decorators import permission_required

attendance_bp = Blueprint('attendance', __name__,
                           template_folder='../../templates/attendance')


@attendance_bp.route('/')
@login_required
@permission_required('take_attendance')
def index():
    sections = Section.query.all()
    today    = date.today()
    return render_template('attendance/index.html',
                           sections=sections, today=today)


@attendance_bp.route('/take/<int:section_id>', methods=['GET', 'POST'])
@login_required
@permission_required('take_attendance')
def take(section_id):
    section  = Section.query.get_or_404(section_id)
    att_date = request.args.get('date', date.today().isoformat())
    att_date = dt.strptime(att_date, '%Y-%m-%d').date()
    students = Student.query.filter_by(section_id=section_id, status='active').all()

    # Existing records for the day
    existing = {a.student_id: a for a in
                StudentAttendance.query.filter_by(date=att_date)
                .filter(StudentAttendance.student_id.in_([s.id for s in students])).all()}

    if request.method == 'POST':
        for student in students:
            status = request.form.get(f'status_{student.id}', 'absent')
            if student.id in existing:
                existing[student.id].status = status
            else:
                rec = StudentAttendance(
                    student_id  = student.id,
                    date        = att_date,
                    status      = status,
                    recorded_by = current_user.id,
                )
                db.session.add(rec)
        db.session.commit()
        flash(f'تم حفظ الحضور ليوم {att_date.strftime("%Y-%m-%d")}.', 'success')
        return redirect(url_for('attendance.index'))

    return render_template('attendance/take.html',
                           section=section, students=students,
                           existing=existing, att_date=att_date)


@attendance_bp.route('/report')
@login_required
@permission_required('take_attendance')
def report():
    section_id = request.args.get('section_id', type=int)
    start      = request.args.get('start', date.today().replace(day=1).isoformat())
    end        = request.args.get('end', date.today().isoformat())
    start_date = dt.strptime(start, '%Y-%m-%d').date()
    end_date   = dt.strptime(end, '%Y-%m-%d').date()

    sections = Section.query.all()
    records  = []
    if section_id:
        students = Student.query.filter_by(section_id=section_id, status='active').all()
        for s in students:
            atts = StudentAttendance.query.filter_by(student_id=s.id)\
                .filter(StudentAttendance.date.between(start_date, end_date)).all()
            records.append({
                'student': s,
                'present': sum(1 for a in atts if a.status == 'present'),
                'absent':  sum(1 for a in atts if a.status == 'absent'),
                'late':    sum(1 for a in atts if a.status == 'late'),
            })

    return render_template('attendance/report.html',
                           records=records, sections=sections,
                           section_id=section_id,
                           start=start, end=end)
