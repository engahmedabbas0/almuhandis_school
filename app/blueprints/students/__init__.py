"""Al-Muhandis – Students Blueprint"""
from flask import (Blueprint, render_template, redirect, url_for,
                   flash, request)
from flask_login import login_required
from app.models import db, Student, Section, Grade, AcademicYear
from app.utils.decorators import permission_required
from app.utils.helpers import save_uploaded_file, generate_student_id

students_bp = Blueprint('students', __name__,
                         template_folder='../../templates/students')


@students_bp.route('/')
@login_required
@permission_required('view_students')
def index():
    page   = request.args.get('page', 1, type=int)
    search = request.args.get('q', '')
    status = request.args.get('status', '')
    query  = Student.query
    if search:
        query = query.filter(
            Student.full_name.ilike(f'%{search}%') |
            Student.student_id.ilike(f'%{search}%')
        )
    if status:
        query = query.filter_by(status=status)
    students = query.order_by(Student.created_at.desc())\
                    .paginate(page=page, per_page=20, error_out=False)
    return render_template('students/index.html',
                           students=students, search=search, status=status)


@students_bp.route('/create', methods=['GET', 'POST'])
@login_required
@permission_required('add_student')
def create():
    sections = Section.query.all()
    if request.method == 'POST':
        from datetime import datetime as dt
        last_student = Student.query.order_by(Student.id.desc()).first()
        student_id   = generate_student_id(last_student.id if last_student else 0)

        photo_path = None
        if 'photo' in request.files:
            photo_path = save_uploaded_file(request.files['photo'], 'students')

        dob_str = request.form.get('date_of_birth')
        dob     = dt.strptime(dob_str, '%Y-%m-%d').date() if dob_str else None

        student = Student(
            student_id        = student_id,
            full_name         = request.form.get('full_name', '').strip(),
            date_of_birth     = dob,
            gender            = request.form.get('gender', ''),
            nationality       = request.form.get('nationality', '').strip(),
            address           = request.form.get('address', '').strip(),
            phone             = request.form.get('phone', '').strip(),
            section_id        = request.form.get('section_id', type=int),
            guardian_name     = request.form.get('guardian_name', '').strip(),
            guardian_phone    = request.form.get('guardian_phone', '').strip(),
            guardian_email    = request.form.get('guardian_email', '').strip(),
            guardian_relation = request.form.get('guardian_relation', '').strip(),
            photo             = photo_path,
            notes             = request.form.get('notes', '').strip(),
        )
        db.session.add(student)
        db.session.commit()
        flash(f'تم إضافة الطالب {student.full_name} برقم {student.student_id}.', 'success')
        return redirect(url_for('students.index'))

    return render_template('students/form.html', student=None, sections=sections)


@students_bp.route('/<int:student_id>/edit', methods=['GET', 'POST'])
@login_required
@permission_required('edit_student')
def edit(student_id):
    student  = Student.query.get_or_404(student_id)
    sections = Section.query.all()
    if request.method == 'POST':
        from datetime import datetime as dt
        student.full_name         = request.form.get('full_name', student.full_name).strip()
        student.gender            = request.form.get('gender', student.gender)
        student.nationality       = request.form.get('nationality', '').strip()
        student.address           = request.form.get('address', '').strip()
        student.phone             = request.form.get('phone', '').strip()
        student.section_id        = request.form.get('section_id', type=int)
        student.guardian_name     = request.form.get('guardian_name', '').strip()
        student.guardian_phone    = request.form.get('guardian_phone', '').strip()
        student.guardian_email    = request.form.get('guardian_email', '').strip()
        student.guardian_relation = request.form.get('guardian_relation', '').strip()
        student.status            = request.form.get('status', student.status)
        student.notes             = request.form.get('notes', '').strip()

        dob_str = request.form.get('date_of_birth')
        if dob_str:
            student.date_of_birth = dt.strptime(dob_str, '%Y-%m-%d').date()

        if 'photo' in request.files and request.files['photo'].filename:
            photo_path = save_uploaded_file(request.files['photo'], 'students')
            if photo_path:
                student.photo = photo_path

        db.session.commit()
        flash('تم تحديث بيانات الطالب بنجاح.', 'success')
        return redirect(url_for('students.view', student_id=student.id))

    return render_template('students/form.html', student=student, sections=sections)


@students_bp.route('/<int:student_id>')
@login_required
@permission_required('view_students')
def view(student_id):
    student = Student.query.get_or_404(student_id)
    return render_template('students/view.html', student=student)


@students_bp.route('/<int:student_id>/delete', methods=['POST'])
@login_required
@permission_required('delete_student')
def delete(student_id):
    student = Student.query.get_or_404(student_id)
    name = student.full_name
    db.session.delete(student)
    db.session.commit()
    flash(f'تم حذف الطالب {name}.', 'success')
    return redirect(url_for('students.index'))


# ─────────────────────────────────────────────────────────────────────────────
#  EXCEL EXPORT
# ─────────────────────────────────────────────────────────────────────────────

@students_bp.route('/export/excel')
@login_required
@permission_required('view_students')
def export_excel():
    from flask import Response
    from app.utils.excel_export import export_students
    status = request.args.get('status', 'active')
    students = Student.query.filter_by(status=status).order_by(Student.full_name).all()
    data = export_students(students)
    if not data:
        flash('مكتبة Excel غير متاحة.', 'warning')
        return redirect(url_for('students.index'))
    from flask import Response
    return Response(
        data,
        mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
        headers={'Content-Disposition': f'attachment; filename=students_{status}.xlsx'}
    )
