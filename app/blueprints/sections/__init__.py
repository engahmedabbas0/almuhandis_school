"""
Al-Muhandis – Sections & Subjects Blueprint
Handles: Grade/Section/Subject CRUD, teacher assignments
"""
from flask import (Blueprint, render_template, redirect, url_for,
                   flash, request)
from flask_login import login_required
from app.models import db, Grade, Section, Subject, AcademicYear, Employee
from app.utils.decorators import admin_required

sections_bp = Blueprint('sections', __name__,
                          template_folder='../../templates/sections')


# ─────────────────────────────────────────────────────────────────────────────
#  OVERVIEW
# ─────────────────────────────────────────────────────────────────────────────

@sections_bp.route('/')
@login_required
@admin_required
def index():
    years    = AcademicYear.query.order_by(AcademicYear.start_date.desc()).all()
    year_id  = request.args.get('year_id', type=int)
    current  = AcademicYear.query.filter_by(is_current=True).first()
    if not year_id and current:
        year_id = current.id

    grades = []
    if year_id:
        grades = Grade.query.filter_by(academic_year_id=year_id).all()

    return render_template('sections/index.html',
                           years=years, grades=grades,
                           year_id=year_id)


# ─────────────────────────────────────────────────────────────────────────────
#  GRADES
# ─────────────────────────────────────────────────────────────────────────────

@sections_bp.route('/grades/create', methods=['POST'])
@login_required
@admin_required
def create_grade():
    name    = request.form.get('name', '').strip()
    year_id = request.form.get('academic_year_id', type=int)
    if name and year_id:
        g = Grade(name=name, academic_year_id=year_id)
        db.session.add(g)
        db.session.commit()
        flash('تم إضافة الصف.', 'success')
    return redirect(url_for('sections.index', year_id=year_id))


@sections_bp.route('/grades/<int:grade_id>/delete', methods=['POST'])
@login_required
@admin_required
def delete_grade(grade_id):
    grade = Grade.query.get_or_404(grade_id)
    year_id = grade.academic_year_id
    db.session.delete(grade)
    db.session.commit()
    flash('تم حذف الصف.', 'success')
    return redirect(url_for('sections.index', year_id=year_id))


# ─────────────────────────────────────────────────────────────────────────────
#  SECTIONS
# ─────────────────────────────────────────────────────────────────────────────

@sections_bp.route('/grades/<int:grade_id>/sections/create', methods=['POST'])
@login_required
@admin_required
def create_section(grade_id):
    grade      = Grade.query.get_or_404(grade_id)
    name       = request.form.get('name', '').strip()
    capacity   = request.form.get('capacity', 30, type=int)
    teacher_id = request.form.get('teacher_id', type=int) or None
    if name:
        s = Section(name=name, grade_id=grade_id,
                    capacity=capacity, teacher_id=teacher_id)
        db.session.add(s)
        db.session.commit()
        flash('تم إضافة الشعبة.', 'success')
    return redirect(url_for('sections.index', year_id=grade.academic_year_id))


@sections_bp.route('/sections/<int:sec_id>/edit', methods=['GET', 'POST'])
@login_required
@admin_required
def edit_section(sec_id):
    section   = Section.query.get_or_404(sec_id)
    teachers  = Employee.query.filter_by(status='active').all()
    if request.method == 'POST':
        section.name       = request.form.get('name', section.name).strip()
        section.capacity   = request.form.get('capacity', section.capacity, type=int)
        section.teacher_id = request.form.get('teacher_id', type=int) or None
        db.session.commit()
        flash('تم تحديث الشعبة.', 'success')
        return redirect(url_for('sections.index',
                                year_id=section.grade.academic_year_id))
    return render_template('sections/edit_section.html',
                           section=section, teachers=teachers)


@sections_bp.route('/sections/<int:sec_id>/delete', methods=['POST'])
@login_required
@admin_required
def delete_section(sec_id):
    section = Section.query.get_or_404(sec_id)
    year_id = section.grade.academic_year_id
    db.session.delete(section)
    db.session.commit()
    flash('تم حذف الشعبة.', 'success')
    return redirect(url_for('sections.index', year_id=year_id))


# ─────────────────────────────────────────────────────────────────────────────
#  SUBJECTS
# ─────────────────────────────────────────────────────────────────────────────

@sections_bp.route('/subjects')
@login_required
@admin_required
def subjects():
    all_subjects = Subject.query.order_by(Subject.name).all()
    return render_template('sections/subjects.html', subjects=all_subjects)


@sections_bp.route('/subjects/create', methods=['POST'])
@login_required
@admin_required
def create_subject():
    name = request.form.get('name', '').strip()
    code = request.form.get('code', '').strip().upper()
    desc = request.form.get('description', '').strip()
    if not name or not code:
        flash('الاسم والرمز مطلوبان.', 'danger')
        return redirect(url_for('sections.subjects'))
    if Subject.query.filter_by(code=code).first():
        flash('رمز المادة مستخدم بالفعل.', 'danger')
        return redirect(url_for('sections.subjects'))
    s = Subject(name=name, code=code, description=desc)
    db.session.add(s)
    db.session.commit()
    flash('تم إضافة المادة.', 'success')
    return redirect(url_for('sections.subjects'))


@sections_bp.route('/subjects/<int:sub_id>/edit', methods=['GET', 'POST'])
@login_required
@admin_required
def edit_subject(sub_id):
    subject = Subject.query.get_or_404(sub_id)
    if request.method == 'POST':
        subject.name        = request.form.get('name', subject.name).strip()
        subject.description = request.form.get('description', '').strip()
        db.session.commit()
        flash('تم تحديث المادة.', 'success')
        return redirect(url_for('sections.subjects'))
    return render_template('sections/edit_subject.html', subject=subject)


@sections_bp.route('/subjects/<int:sub_id>/delete', methods=['POST'])
@login_required
@admin_required
def delete_subject(sub_id):
    subject = Subject.query.get_or_404(sub_id)
    db.session.delete(subject)
    db.session.commit()
    flash('تم حذف المادة.', 'success')
    return redirect(url_for('sections.subjects'))
