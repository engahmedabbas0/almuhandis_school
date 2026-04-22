"""Al-Muhandis – Grades Blueprint"""
from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user
from datetime import datetime as dt

from app.models import db, Exam, ExamResult, ExamType, Subject, Section, Student, AcademicYear
from app.utils.decorators import permission_required
from app.utils.helpers import calculate_grade_letter

grades_bp = Blueprint('grades', __name__, template_folder='../../templates/grades')


@grades_bp.route('/')
@login_required
@permission_required('enter_grades')
def index():
    exams = Exam.query.order_by(Exam.exam_date.desc()).all()
    return render_template('grades/index.html', exams=exams)


@grades_bp.route('/exams/create', methods=['GET', 'POST'])
@login_required
@permission_required('enter_grades')
def create_exam():
    exam_types = ExamType.query.all()
    subjects   = Subject.query.all()
    sections   = Section.query.all()
    years      = AcademicYear.query.order_by(AcademicYear.start_date.desc()).all()

    if request.method == 'POST':
        exam = Exam(
            exam_type_id     = request.form.get('exam_type_id', type=int),
            subject_id       = request.form.get('subject_id', type=int),
            section_id       = request.form.get('section_id', type=int),
            academic_year_id = request.form.get('academic_year_id', type=int),
            exam_date        = dt.strptime(request.form.get('exam_date'), '%Y-%m-%d').date(),
            max_marks        = float(request.form.get('max_marks', 100)),
            pass_marks       = float(request.form.get('pass_marks', 50)),
        )
        db.session.add(exam)
        db.session.commit()
        flash('تم إنشاء الاختبار. يمكنك الآن إدخال الدرجات.', 'success')
        return redirect(url_for('grades.enter_results', exam_id=exam.id))

    return render_template('grades/exam_form.html',
                           exam_types=exam_types, subjects=subjects,
                           sections=sections, years=years)


@grades_bp.route('/exams/<int:exam_id>/results', methods=['GET', 'POST'])
@login_required
@permission_required('enter_grades')
def enter_results(exam_id):
    exam     = Exam.query.get_or_404(exam_id)
    students = Student.query.filter_by(section_id=exam.section_id, status='active').all()
    existing = {r.student_id: r for r in ExamResult.query.filter_by(exam_id=exam_id).all()}

    if request.method == 'POST':
        for student in students:
            marks_str = request.form.get(f'marks_{student.id}', '')
            if marks_str == '':
                continue
            marks = float(marks_str)
            grade = calculate_grade_letter(marks, float(exam.max_marks))
            is_p  = marks >= float(exam.pass_marks)

            if student.id in existing:
                existing[student.id].marks       = marks
                existing[student.id].grade_letter = grade
                existing[student.id].is_pass      = is_p
                existing[student.id].entered_by   = current_user.id
            else:
                res = ExamResult(
                    exam_id     = exam_id,
                    student_id  = student.id,
                    marks       = marks,
                    grade_letter = grade,
                    is_pass     = is_p,
                    entered_by  = current_user.id,
                )
                db.session.add(res)

        db.session.commit()

        # Calculate ranks
        results = ExamResult.query.filter_by(exam_id=exam_id)\
                                  .order_by(ExamResult.marks.desc()).all()
        for rank, res in enumerate(results, 1):
            res.rank = rank
        db.session.commit()

        flash('تم حفظ الدرجات وحساب الترتيب.', 'success')
        return redirect(url_for('grades.index'))

    return render_template('grades/results_form.html',
                           exam=exam, students=students, existing=existing)


@grades_bp.route('/report')
@login_required
@permission_required('enter_grades')
def report():
    section_id = request.args.get('section_id', type=int)
    sections   = Section.query.all()
    results    = []
    if section_id:
        students = Student.query.filter_by(section_id=section_id, status='active').all()
        for s in students:
            s_results = ExamResult.query.filter_by(student_id=s.id).all()
            if s_results:
                avg = sum(float(r.marks) for r in s_results) / len(s_results)
                results.append({'student': s, 'avg': round(avg, 2),
                                'count': len(s_results)})
        results.sort(key=lambda x: x['avg'], reverse=True)
    return render_template('grades/report.html',
                           results=results, sections=sections,
                           section_id=section_id)
