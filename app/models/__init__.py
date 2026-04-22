"""
Al-Muhandis School Management System
Database Models
"""
from datetime import datetime, date
from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from flask_bcrypt import Bcrypt

db = SQLAlchemy()
bcrypt = Bcrypt()


# ─────────────────────────────────────────────────────────────────────────────
#  PERMISSIONS & ROLES
# ─────────────────────────────────────────────────────────────────────────────

class Permission(db.Model):
    __tablename__ = 'permissions'

    id         = db.Column(db.Integer, primary_key=True)
    name       = db.Column(db.String(100), unique=True, nullable=False)
    label      = db.Column(db.String(150), nullable=False)
    category   = db.Column(db.String(80), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def __repr__(self):
        return f'<Permission {self.name}>'


class Role(db.Model):
    __tablename__ = 'roles'

    id          = db.Column(db.Integer, primary_key=True)
    name        = db.Column(db.String(80), unique=True, nullable=False)
    label       = db.Column(db.String(120), nullable=False)
    description = db.Column(db.Text)
    is_admin    = db.Column(db.Boolean, default=False)
    created_at  = db.Column(db.DateTime, default=datetime.utcnow)

    # M2M: Role ↔ Permission
    permissions = db.relationship('Permission', secondary='role_permissions',
                                   backref=db.backref('roles', lazy='dynamic'))
    users       = db.relationship('User', backref='role', lazy='dynamic')

    def __repr__(self):
        return f'<Role {self.name}>'


role_permissions = db.Table(
    'role_permissions',
    db.Column('role_id',       db.Integer, db.ForeignKey('roles.id'),       primary_key=True),
    db.Column('permission_id', db.Integer, db.ForeignKey('permissions.id'), primary_key=True)
)

# Per-user extra permissions (beyond role)
user_permissions = db.Table(
    'user_permissions',
    db.Column('user_id',       db.Integer, db.ForeignKey('users.id'),        primary_key=True),
    db.Column('permission_id', db.Integer, db.ForeignKey('permissions.id'),  primary_key=True)
)


# ─────────────────────────────────────────────────────────────────────────────
#  USERS
# ─────────────────────────────────────────────────────────────────────────────

class User(UserMixin, db.Model):
    __tablename__ = 'users'

    id              = db.Column(db.Integer, primary_key=True)
    username        = db.Column(db.String(80),  unique=True, nullable=False, index=True)
    email           = db.Column(db.String(180), unique=True, nullable=False, index=True)
    password_hash   = db.Column(db.String(256), nullable=False)
    full_name       = db.Column(db.String(200), nullable=False)
    role_id         = db.Column(db.Integer, db.ForeignKey('roles.id'), nullable=False)
    is_active       = db.Column(db.Boolean, default=True)
    avatar          = db.Column(db.String(255), nullable=True)
    phone           = db.Column(db.String(30), nullable=True)
    last_login      = db.Column(db.DateTime, nullable=True)
    created_at      = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at      = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Extra per-user permissions granted by Admin
    extra_permissions = db.relationship('Permission', secondary='user_permissions',
                                         backref=db.backref('users', lazy='dynamic'))

    def set_password(self, password):
        self.password_hash = bcrypt.generate_password_hash(password).decode('utf-8')

    def check_password(self, password):
        return bcrypt.check_password_hash(self.password_hash, password)

    def has_permission(self, perm_name):
        """Admin has all permissions. Others need explicit grant."""
        if self.role and self.role.is_admin:
            return True
        role_perms = {p.name for p in self.role.permissions} if self.role else set()
        user_perms = {p.name for p in self.extra_permissions}
        return perm_name in (role_perms | user_perms)

    def get_all_permissions(self):
        role_perms = {p.name for p in self.role.permissions} if self.role else set()
        user_perms = {p.name for p in self.extra_permissions}
        return role_perms | user_perms

    def __repr__(self):
        return f'<User {self.username}>'


# ─────────────────────────────────────────────────────────────────────────────
#  ACADEMIC STRUCTURE
# ─────────────────────────────────────────────────────────────────────────────

class AcademicYear(db.Model):
    __tablename__ = 'academic_years'

    id         = db.Column(db.Integer, primary_key=True)
    name       = db.Column(db.String(50), nullable=False)   # e.g. "2024-2025"
    start_date = db.Column(db.Date, nullable=False)
    end_date   = db.Column(db.Date, nullable=False)
    is_current = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    grades     = db.relationship('Grade', backref='academic_year', lazy='dynamic')

    def __repr__(self):
        return f'<AcademicYear {self.name}>'


class Grade(db.Model):
    __tablename__ = 'grades'

    id               = db.Column(db.Integer, primary_key=True)
    name             = db.Column(db.String(100), nullable=False)  # "Grade 1", "Grade 10" ...
    academic_year_id = db.Column(db.Integer, db.ForeignKey('academic_years.id'), nullable=False)
    created_at       = db.Column(db.DateTime, default=datetime.utcnow)

    sections = db.relationship('Section', backref='grade', lazy='dynamic')

    def __repr__(self):
        return f'<Grade {self.name}>'


class Section(db.Model):
    __tablename__ = 'sections'

    id         = db.Column(db.Integer, primary_key=True)
    name       = db.Column(db.String(50), nullable=False)    # "A", "B", "Alpha" ...
    grade_id   = db.Column(db.Integer, db.ForeignKey('grades.id'), nullable=False)
    teacher_id = db.Column(db.Integer, db.ForeignKey('employees.id'), nullable=True)
    capacity   = db.Column(db.Integer, default=30)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    students  = db.relationship('Student', backref='section', lazy='dynamic')

    def __repr__(self):
        return f'<Section {self.name}>'


class Subject(db.Model):
    __tablename__ = 'subjects'

    id          = db.Column(db.Integer, primary_key=True)
    name        = db.Column(db.String(150), nullable=False)
    code        = db.Column(db.String(20), unique=True, nullable=False)
    description = db.Column(db.Text, nullable=True)
    created_at  = db.Column(db.DateTime, default=datetime.utcnow)

    def __repr__(self):
        return f'<Subject {self.name}>'


# Teacher ↔ Subject assignment per section
teacher_subjects = db.Table(
    'teacher_subjects',
    db.Column('employee_id', db.Integer, db.ForeignKey('employees.id'), primary_key=True),
    db.Column('subject_id',  db.Integer, db.ForeignKey('subjects.id'),  primary_key=True),
    db.Column('section_id',  db.Integer, db.ForeignKey('sections.id'),  primary_key=True)
)


# ─────────────────────────────────────────────────────────────────────────────
#  STUDENTS
# ─────────────────────────────────────────────────────────────────────────────

class Student(db.Model):
    __tablename__ = 'students'

    id              = db.Column(db.Integer, primary_key=True)
    student_id      = db.Column(db.String(20), unique=True, nullable=False, index=True)
    full_name       = db.Column(db.String(200), nullable=False)
    date_of_birth   = db.Column(db.Date, nullable=False)
    gender          = db.Column(db.String(10), nullable=False)   # male / female
    nationality     = db.Column(db.String(80), nullable=True)
    address         = db.Column(db.Text, nullable=True)
    phone           = db.Column(db.String(30), nullable=True)
    photo           = db.Column(db.String(255), nullable=True)

    # Academic placement
    section_id      = db.Column(db.Integer, db.ForeignKey('sections.id'), nullable=True)

    # Guardian
    guardian_name   = db.Column(db.String(200), nullable=True)
    guardian_phone  = db.Column(db.String(30), nullable=True)
    guardian_email  = db.Column(db.String(180), nullable=True)
    guardian_relation = db.Column(db.String(50), nullable=True)

    # Status
    status          = db.Column(db.String(20), default='active')   # active / transferred / withdrawn / graduated
    enrollment_date = db.Column(db.Date, default=date.today)
    notes           = db.Column(db.Text, nullable=True)
    created_at      = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at      = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    attendances     = db.relationship('StudentAttendance', backref='student', lazy='dynamic')
    fee_records     = db.relationship('FeeRecord', backref='student', lazy='dynamic')
    exam_results    = db.relationship('ExamResult', backref='student', lazy='dynamic')

    def __repr__(self):
        return f'<Student {self.student_id} – {self.full_name}>'


# ─────────────────────────────────────────────────────────────────────────────
#  EMPLOYEES
# ─────────────────────────────────────────────────────────────────────────────

class Employee(db.Model):
    __tablename__ = 'employees'

    id              = db.Column(db.Integer, primary_key=True)
    employee_id     = db.Column(db.String(20), unique=True, nullable=False, index=True)
    full_name       = db.Column(db.String(200), nullable=False)
    job_title       = db.Column(db.String(150), nullable=False)
    department      = db.Column(db.String(100), nullable=True)
    date_of_birth   = db.Column(db.Date, nullable=True)
    gender          = db.Column(db.String(10), nullable=True)
    nationality     = db.Column(db.String(80), nullable=True)
    phone           = db.Column(db.String(30), nullable=True)
    email           = db.Column(db.String(180), nullable=True, unique=True)
    address         = db.Column(db.Text, nullable=True)
    photo           = db.Column(db.String(255), nullable=True)

    # Financial
    base_salary     = db.Column(db.Numeric(12, 2), nullable=False, default=0)
    hire_date       = db.Column(db.Date, default=date.today)
    contract_type   = db.Column(db.String(30), nullable=True)  # full-time / part-time

    # Status
    status          = db.Column(db.String(20), default='active')  # active / on_leave / terminated
    notes           = db.Column(db.Text, nullable=True)
    created_at      = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at      = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Linked user account (optional)
    user_id         = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)

    # Relationships
    sections_managed = db.relationship('Section', backref='teacher', lazy='dynamic',
                                        foreign_keys='Section.teacher_id')
    salary_records   = db.relationship('SalaryRecord', backref='employee', lazy='dynamic')
    evaluations      = db.relationship('EmployeeEvaluation', backref='employee', lazy='dynamic')
    attendances      = db.relationship('EmployeeAttendance', backref='employee', lazy='dynamic')

    def __repr__(self):
        return f'<Employee {self.employee_id} – {self.full_name}>'


class EmployeeDocument(db.Model):
    __tablename__ = 'employee_documents'

    id          = db.Column(db.Integer, primary_key=True)
    employee_id = db.Column(db.Integer, db.ForeignKey('employees.id'), nullable=False)
    title       = db.Column(db.String(200), nullable=False)
    file_path   = db.Column(db.String(255), nullable=False)
    doc_type    = db.Column(db.String(80), nullable=True)
    uploaded_at = db.Column(db.DateTime, default=datetime.utcnow)

    employee    = db.relationship('Employee', backref='documents')


# ─────────────────────────────────────────────────────────────────────────────
#  FEES
# ─────────────────────────────────────────────────────────────────────────────

class FeeType(db.Model):
    __tablename__ = 'fee_types'

    id          = db.Column(db.Integer, primary_key=True)
    name        = db.Column(db.String(150), nullable=False)
    description = db.Column(db.Text, nullable=True)
    created_at  = db.Column(db.DateTime, default=datetime.utcnow)

    fee_records = db.relationship('FeeRecord', backref='fee_type', lazy='dynamic')


class FeeRecord(db.Model):
    __tablename__ = 'fee_records'

    id               = db.Column(db.Integer, primary_key=True)
    student_id       = db.Column(db.Integer, db.ForeignKey('students.id'), nullable=False)
    fee_type_id      = db.Column(db.Integer, db.ForeignKey('fee_types.id'), nullable=False)
    academic_year_id = db.Column(db.Integer, db.ForeignKey('academic_years.id'), nullable=False)
    total_amount     = db.Column(db.Numeric(12, 2), nullable=False)
    discount         = db.Column(db.Numeric(12, 2), default=0)
    notes            = db.Column(db.Text, nullable=True)
    created_at       = db.Column(db.DateTime, default=datetime.utcnow)

    installments     = db.relationship('FeeInstallment', backref='fee_record', lazy='dynamic')
    academic_year    = db.relationship('AcademicYear', backref='fee_records')

    @property
    def net_amount(self):
        return float(self.total_amount) - float(self.discount)

    @property
    def total_paid(self):
        return sum(float(p.amount) for p in self.installments if p.status == 'paid')

    @property
    def remaining(self):
        return self.net_amount - self.total_paid


class FeeInstallment(db.Model):
    __tablename__ = 'fee_installments'

    id            = db.Column(db.Integer, primary_key=True)
    fee_record_id = db.Column(db.Integer, db.ForeignKey('fee_records.id'), nullable=False)
    installment_no = db.Column(db.Integer, nullable=False)
    amount        = db.Column(db.Numeric(12, 2), nullable=False)
    due_date      = db.Column(db.Date, nullable=False)
    paid_date     = db.Column(db.Date, nullable=True)
    status        = db.Column(db.String(20), default='pending')  # pending / paid / overdue
    receipt_no    = db.Column(db.String(50), unique=True, nullable=True)
    collected_by  = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)
    notes         = db.Column(db.Text, nullable=True)
    created_at    = db.Column(db.DateTime, default=datetime.utcnow)

    collector     = db.relationship('User', foreign_keys=[collected_by])


# ─────────────────────────────────────────────────────────────────────────────
#  REVENUES & EXPENSES
# ─────────────────────────────────────────────────────────────────────────────

class RevenueCategory(db.Model):
    __tablename__ = 'revenue_categories'

    id   = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(150), unique=True, nullable=False)

    revenues = db.relationship('Revenue', backref='category', lazy='dynamic')


class Revenue(db.Model):
    __tablename__ = 'revenues'

    id          = db.Column(db.Integer, primary_key=True)
    category_id = db.Column(db.Integer, db.ForeignKey('revenue_categories.id'), nullable=False)
    amount      = db.Column(db.Numeric(12, 2), nullable=False)
    description = db.Column(db.Text, nullable=True)
    date        = db.Column(db.Date, nullable=False, default=date.today)
    recorded_by = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)
    created_at  = db.Column(db.DateTime, default=datetime.utcnow)

    recorder    = db.relationship('User', foreign_keys=[recorded_by])


class ExpenseCategory(db.Model):
    __tablename__ = 'expense_categories'

    id   = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(150), unique=True, nullable=False)

    expenses = db.relationship('Expense', backref='category', lazy='dynamic')


class Expense(db.Model):
    __tablename__ = 'expenses'

    id          = db.Column(db.Integer, primary_key=True)
    category_id = db.Column(db.Integer, db.ForeignKey('expense_categories.id'), nullable=False)
    amount      = db.Column(db.Numeric(12, 2), nullable=False)
    description = db.Column(db.Text, nullable=True)
    date        = db.Column(db.Date, nullable=False, default=date.today)
    approved_by = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)
    receipt     = db.Column(db.String(255), nullable=True)
    created_at  = db.Column(db.DateTime, default=datetime.utcnow)

    approver    = db.relationship('User', foreign_keys=[approved_by])


# ─────────────────────────────────────────────────────────────────────────────
#  SALARY SYSTEM
# ─────────────────────────────────────────────────────────────────────────────

class SalaryRecord(db.Model):
    __tablename__ = 'salary_records'

    id           = db.Column(db.Integer, primary_key=True)
    employee_id  = db.Column(db.Integer, db.ForeignKey('employees.id'), nullable=False)
    month        = db.Column(db.Integer, nullable=False)
    year         = db.Column(db.Integer, nullable=False)
    base_salary  = db.Column(db.Numeric(12, 2), nullable=False)
    allowances   = db.Column(db.Numeric(12, 2), default=0)
    deductions   = db.Column(db.Numeric(12, 2), default=0)
    net_salary   = db.Column(db.Numeric(12, 2), nullable=False)
    paid_date    = db.Column(db.Date, nullable=True)
    status       = db.Column(db.String(20), default='pending')  # pending / paid
    notes        = db.Column(db.Text, nullable=True)
    created_by   = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)
    created_at   = db.Column(db.DateTime, default=datetime.utcnow)

    creator      = db.relationship('User', foreign_keys=[created_by])

    __table_args__ = (
        db.UniqueConstraint('employee_id', 'month', 'year', name='uq_salary_month_year'),
    )


# ─────────────────────────────────────────────────────────────────────────────
#  ATTENDANCE
# ─────────────────────────────────────────────────────────────────────────────

class StudentAttendance(db.Model):
    __tablename__ = 'student_attendance'

    id          = db.Column(db.Integer, primary_key=True)
    student_id  = db.Column(db.Integer, db.ForeignKey('students.id'), nullable=False)
    date        = db.Column(db.Date, nullable=False, default=date.today)
    status      = db.Column(db.String(20), nullable=False)   # present / absent / late
    recorded_by = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    notes       = db.Column(db.Text, nullable=True)
    created_at  = db.Column(db.DateTime, default=datetime.utcnow)

    recorder    = db.relationship('User', foreign_keys=[recorded_by])

    __table_args__ = (
        db.UniqueConstraint('student_id', 'date', name='uq_student_date'),
    )


class EmployeeAttendance(db.Model):
    __tablename__ = 'employee_attendance'

    id          = db.Column(db.Integer, primary_key=True)
    employee_id = db.Column(db.Integer, db.ForeignKey('employees.id'), nullable=False)
    date        = db.Column(db.Date, nullable=False, default=date.today)
    status      = db.Column(db.String(20), nullable=False)   # present / absent / late
    check_in    = db.Column(db.Time, nullable=True)
    check_out   = db.Column(db.Time, nullable=True)
    recorded_by = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)
    notes       = db.Column(db.Text, nullable=True)
    created_at  = db.Column(db.DateTime, default=datetime.utcnow)

    __table_args__ = (
        db.UniqueConstraint('employee_id', 'date', name='uq_employee_date'),
    )


# ─────────────────────────────────────────────────────────────────────────────
#  EXAMS & GRADES
# ─────────────────────────────────────────────────────────────────────────────

class ExamType(db.Model):
    __tablename__ = 'exam_types'

    id         = db.Column(db.Integer, primary_key=True)
    name       = db.Column(db.String(100), nullable=False)   # Monthly / Midterm / Final
    weight     = db.Column(db.Numeric(5, 2), default=100)    # percentage weight
    created_at = db.Column(db.DateTime, default=datetime.utcnow)


class Exam(db.Model):
    __tablename__ = 'exams'

    id               = db.Column(db.Integer, primary_key=True)
    exam_type_id     = db.Column(db.Integer, db.ForeignKey('exam_types.id'), nullable=False)
    subject_id       = db.Column(db.Integer, db.ForeignKey('subjects.id'), nullable=False)
    section_id       = db.Column(db.Integer, db.ForeignKey('sections.id'), nullable=False)
    academic_year_id = db.Column(db.Integer, db.ForeignKey('academic_years.id'), nullable=False)
    exam_date        = db.Column(db.Date, nullable=False)
    max_marks        = db.Column(db.Numeric(6, 2), nullable=False, default=100)
    pass_marks       = db.Column(db.Numeric(6, 2), nullable=False, default=50)
    created_at       = db.Column(db.DateTime, default=datetime.utcnow)

    exam_type     = db.relationship('ExamType', backref='exams')
    subject       = db.relationship('Subject', backref='exams')
    section       = db.relationship('Section', backref='exams')
    academic_year = db.relationship('AcademicYear', backref='exams')
    results       = db.relationship('ExamResult', backref='exam', lazy='dynamic')


class ExamResult(db.Model):
    __tablename__ = 'exam_results'

    id          = db.Column(db.Integer, primary_key=True)
    exam_id     = db.Column(db.Integer, db.ForeignKey('exams.id'), nullable=False)
    student_id  = db.Column(db.Integer, db.ForeignKey('students.id'), nullable=False)
    marks       = db.Column(db.Numeric(6, 2), nullable=False)
    grade_letter = db.Column(db.String(5), nullable=True)   # A+ / A / B / ...
    is_pass     = db.Column(db.Boolean, nullable=True)
    rank        = db.Column(db.Integer, nullable=True)
    entered_by  = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)
    notes       = db.Column(db.Text, nullable=True)
    created_at  = db.Column(db.DateTime, default=datetime.utcnow)

    enterer     = db.relationship('User', foreign_keys=[entered_by])

    __table_args__ = (
        db.UniqueConstraint('exam_id', 'student_id', name='uq_exam_student'),
    )


# ─────────────────────────────────────────────────────────────────────────────
#  EMPLOYEE EVALUATION
# ─────────────────────────────────────────────────────────────────────────────

class EmployeeEvaluation(db.Model):
    __tablename__ = 'employee_evaluations'

    id              = db.Column(db.Integer, primary_key=True)
    employee_id     = db.Column(db.Integer, db.ForeignKey('employees.id'), nullable=False)
    evaluator_id    = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    period          = db.Column(db.String(50), nullable=False)  # "Q1 2025"
    performance     = db.Column(db.Integer, nullable=False)      # 1–10
    discipline      = db.Column(db.Integer, nullable=False)
    attendance_score = db.Column(db.Integer, nullable=False)
    final_score     = db.Column(db.Numeric(5, 2), nullable=True)
    notes           = db.Column(db.Text, nullable=True)
    created_at      = db.Column(db.DateTime, default=datetime.utcnow)

    evaluator       = db.relationship('User', foreign_keys=[evaluator_id])


# ─────────────────────────────────────────────────────────────────────────────
#  NOTIFICATIONS
# ─────────────────────────────────────────────────────────────────────────────

class Notification(db.Model):
    __tablename__ = 'notifications'

    id          = db.Column(db.Integer, primary_key=True)
    title       = db.Column(db.String(200), nullable=False)
    body        = db.Column(db.Text, nullable=False)
    ntype       = db.Column(db.String(50), nullable=False)   # absence / grade / payment / announcement
    target_role = db.Column(db.String(50), nullable=True)    # null = all users
    is_read     = db.Column(db.Boolean, default=False)
    created_by  = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)
    created_at  = db.Column(db.DateTime, default=datetime.utcnow)

    creator     = db.relationship('User', foreign_keys=[created_by],
                                   backref='sent_notifications')

    # Per-user read tracking
    reads       = db.relationship('NotificationRead', backref='notification', lazy='dynamic')


class NotificationRead(db.Model):
    __tablename__ = 'notification_reads'

    id              = db.Column(db.Integer, primary_key=True)
    notification_id = db.Column(db.Integer, db.ForeignKey('notifications.id'), nullable=False)
    user_id         = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    read_at         = db.Column(db.DateTime, default=datetime.utcnow)

    __table_args__ = (
        db.UniqueConstraint('notification_id', 'user_id', name='uq_notif_user'),
    )


# ─────────────────────────────────────────────────────────────────────────────
#  SCHEDULES
# ─────────────────────────────────────────────────────────────────────────────

class Schedule(db.Model):
    __tablename__ = 'schedules'

    id          = db.Column(db.Integer, primary_key=True)
    section_id  = db.Column(db.Integer, db.ForeignKey('sections.id'), nullable=False)
    subject_id  = db.Column(db.Integer, db.ForeignKey('subjects.id'), nullable=False)
    teacher_id  = db.Column(db.Integer, db.ForeignKey('employees.id'), nullable=True)
    day_of_week = db.Column(db.Integer, nullable=False)    # 0=Sun … 6=Sat
    start_time  = db.Column(db.Time, nullable=False)
    end_time    = db.Column(db.Time, nullable=False)
    room        = db.Column(db.String(50), nullable=True)
    created_at  = db.Column(db.DateTime, default=datetime.utcnow)

    section     = db.relationship('Section', backref='schedules')
    subject     = db.relationship('Subject', backref='schedules')
    teacher     = db.relationship('Employee', backref='schedules',
                                   foreign_keys=[teacher_id])


# ─────────────────────────────────────────────────────────────────────────────
#  AUDIT LOG
# ─────────────────────────────────────────────────────────────────────────────

class AuditLog(db.Model):
    __tablename__ = 'audit_logs'

    id          = db.Column(db.Integer, primary_key=True)
    user_id     = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)
    action      = db.Column(db.String(100), nullable=False)
    resource    = db.Column(db.String(100), nullable=True)
    resource_id = db.Column(db.Integer, nullable=True)
    details     = db.Column(db.Text, nullable=True)
    ip_address  = db.Column(db.String(50), nullable=True)
    created_at  = db.Column(db.DateTime, default=datetime.utcnow)

    user        = db.relationship('User', foreign_keys=[user_id],
                                   backref='audit_logs')
