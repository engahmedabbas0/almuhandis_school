"""
Al-Muhandis – Schedules Blueprint
Handles: Weekly class timetables per section, exam schedules
"""
from flask import (Blueprint, render_template, redirect, url_for,
                   flash, request, jsonify)
from flask_login import login_required
from app.models import db, Schedule, Section, Subject, Employee, Grade, AcademicYear
from app.utils.decorators import admin_required

schedules_bp = Blueprint('schedules', __name__,
                           template_folder='../../templates/schedules')

DAYS = ['الأحد', 'الاثنين', 'الثلاثاء', 'الأربعاء', 'الخميس', 'الجمعة', 'السبت']


@schedules_bp.route('/')
@login_required
@admin_required
def index():
    sections = Section.query.join(Grade).order_by(Grade.name, Section.name).all()
    sec_id   = request.args.get('section_id', type=int)
    if not sec_id and sections:
        sec_id = sections[0].id

    schedule_grid = {}
    if sec_id:
        entries = Schedule.query.filter_by(section_id=sec_id).all()
        for e in entries:
            schedule_grid.setdefault(e.day_of_week, []).append(e)
        for day in schedule_grid:
            schedule_grid[day].sort(key=lambda x: x.start_time)

    subjects  = Subject.query.order_by(Subject.name).all()
    teachers  = Employee.query.filter_by(status='active').order_by(Employee.full_name).all()

    return render_template('schedules/index.html',
                           sections=sections, sec_id=sec_id,
                           schedule_grid=schedule_grid,
                           subjects=subjects, teachers=teachers,
                           days=DAYS)


@schedules_bp.route('/create', methods=['POST'])
@login_required
@admin_required
def create():
    from datetime import time as t
    sec_id     = request.form.get('section_id', type=int)
    subject_id = request.form.get('subject_id', type=int)
    teacher_id = request.form.get('teacher_id', type=int) or None
    day        = request.form.get('day_of_week', type=int)
    start_str  = request.form.get('start_time')
    end_str    = request.form.get('end_time')
    room       = request.form.get('room', '').strip()

    if not all([sec_id, subject_id, day is not None, start_str, end_str]):
        flash('جميع الحقول الإلزامية مطلوبة.', 'danger')
        return redirect(url_for('schedules.index', section_id=sec_id))

    sh, sm = map(int, start_str.split(':'))
    eh, em = map(int, end_str.split(':'))

    entry = Schedule(
        section_id  = sec_id,
        subject_id  = subject_id,
        teacher_id  = teacher_id,
        day_of_week = day,
        start_time  = t(sh, sm),
        end_time    = t(eh, em),
        room        = room or None,
    )
    db.session.add(entry)
    db.session.commit()
    flash('تم إضافة الحصة.', 'success')
    return redirect(url_for('schedules.index', section_id=sec_id))


@schedules_bp.route('/<int:entry_id>/delete', methods=['POST'])
@login_required
@admin_required
def delete(entry_id):
    entry = Schedule.query.get_or_404(entry_id)
    sec_id = entry.section_id
    db.session.delete(entry)
    db.session.commit()
    flash('تم حذف الحصة.', 'success')
    return redirect(url_for('schedules.index', section_id=sec_id))
