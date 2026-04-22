"""
Al-Muhandis – Admin Blueprint
Handles: Dashboard, User Management, Role/Permission Management
"""
from flask import (Blueprint, render_template, redirect, url_for,
                   flash, request, jsonify)
from flask_login import login_required, current_user
from sqlalchemy import func
from datetime import date, timedelta

from app.models import (db, User, Role, Permission, Employee, Student,
                         FeeInstallment, StudentAttendance, Revenue, Expense,
                         Notification, AcademicYear)
from app.utils.decorators import admin_required, permission_required

admin_bp = Blueprint('admin', __name__, template_folder='../../templates/admin')

# ─────────────────────────────────────────────────────────────────────────────
#  DASHBOARD
# ─────────────────────────────────────────────────────────────────────────────

@admin_bp.route('/dashboard')
@login_required
def dashboard():
    today = date.today()

    # Core stats
    stats = {
        'total_students':  Student.query.filter_by(status='active').count(),
        'total_employees': Employee.query.filter_by(status='active').count(),
        'total_users':     User.query.filter_by(is_active=True).count(),
    }

    # Fees summary
    paid_today = db.session.query(func.sum(FeeInstallment.amount))\
        .filter_by(status='paid')\
        .filter(FeeInstallment.paid_date == today).scalar() or 0

    overdue = FeeInstallment.query\
        .filter_by(status='pending')\
        .filter(FeeInstallment.due_date < today).count()

    stats['fees_collected_today'] = float(paid_today)
    stats['overdue_installments'] = overdue

    # Attendance today
    present_today = StudentAttendance.query\
        .filter_by(date=today, status='present').count()
    absent_today = StudentAttendance.query\
        .filter_by(date=today, status='absent').count()
    stats['present_today'] = present_today
    stats['absent_today']  = absent_today

    # Revenue vs Expense this month
    first_of_month = today.replace(day=1)
    monthly_revenue = db.session.query(func.sum(Revenue.amount))\
        .filter(Revenue.date >= first_of_month).scalar() or 0
    monthly_expense = db.session.query(func.sum(Expense.amount))\
        .filter(Expense.date >= first_of_month).scalar() or 0
    stats['monthly_revenue'] = float(monthly_revenue)
    stats['monthly_expense'] = float(monthly_expense)
    stats['monthly_balance'] = float(monthly_revenue) - float(monthly_expense)

    # Last 5 notifications
    recent_notifications = Notification.query\
        .order_by(Notification.created_at.desc()).limit(5).all()

    # Recent students
    recent_students = Student.query\
        .order_by(Student.created_at.desc()).limit(5).all()

    return render_template('admin/dashboard.html',
                           stats=stats,
                           recent_notifications=recent_notifications,
                           recent_students=recent_students,
                           today=today)


# ─────────────────────────────────────────────────────────────────────────────
#  USER MANAGEMENT
# ─────────────────────────────────────────────────────────────────────────────

@admin_bp.route('/users')
@login_required
@admin_required
def users_list():
    page  = request.args.get('page', 1, type=int)
    search = request.args.get('q', '')
    query = User.query
    if search:
        query = query.filter(
            User.full_name.ilike(f'%{search}%') |
            User.username.ilike(f'%{search}%')
        )
    users = query.order_by(User.created_at.desc())\
                 .paginate(page=page, per_page=20, error_out=False)
    roles = Role.query.all()
    return render_template('admin/users_list.html',
                           users=users, roles=roles, search=search)


@admin_bp.route('/users/create', methods=['GET', 'POST'])
@login_required
@admin_required
def create_user():
    roles = Role.query.all()
    if request.method == 'POST':
        username  = request.form.get('username', '').strip()
        email     = request.form.get('email', '').strip()
        full_name = request.form.get('full_name', '').strip()
        password  = request.form.get('password', '')
        role_id   = request.form.get('role_id', type=int)

        # Validation
        errors = []
        if not username: errors.append('اسم المستخدم مطلوب.')
        if User.query.filter_by(username=username).first():
            errors.append('اسم المستخدم مستخدم بالفعل.')
        if not email: errors.append('البريد الإلكتروني مطلوب.')
        if User.query.filter_by(email=email).first():
            errors.append('البريد الإلكتروني مستخدم بالفعل.')
        if not password or len(password) < 6:
            errors.append('كلمة المرور يجب أن تكون 6 أحرف على الأقل.')
        if not role_id: errors.append('الدور مطلوب.')

        if errors:
            for e in errors:
                flash(e, 'danger')
            return render_template('admin/user_form.html', roles=roles)

        user = User(username=username, email=email,
                    full_name=full_name, role_id=role_id)
        user.set_password(password)
        db.session.add(user)
        db.session.commit()
        flash(f'تم إنشاء المستخدم {username} بنجاح.', 'success')
        return redirect(url_for('admin.users_list'))

    return render_template('admin/user_form.html', roles=roles, user=None)


@admin_bp.route('/users/<int:user_id>/edit', methods=['GET', 'POST'])
@login_required
@admin_required
def edit_user(user_id):
    user  = User.query.get_or_404(user_id)
    roles = Role.query.all()
    all_permissions = Permission.query.order_by(Permission.category, Permission.name).all()

    if request.method == 'POST':
        user.full_name = request.form.get('full_name', user.full_name).strip()
        user.email     = request.form.get('email', user.email).strip()
        user.phone     = request.form.get('phone', '').strip()
        user.role_id   = request.form.get('role_id', type=int) or user.role_id
        user.is_active = bool(request.form.get('is_active'))

        new_password = request.form.get('new_password', '')
        if new_password and len(new_password) >= 6:
            user.set_password(new_password)

        # Update extra permissions
        selected_perm_ids = request.form.getlist('permissions', type=int)
        user.extra_permissions = Permission.query.filter(
            Permission.id.in_(selected_perm_ids)
        ).all()

        db.session.commit()
        flash('تم تحديث بيانات المستخدم بنجاح.', 'success')
        return redirect(url_for('admin.users_list'))

    return render_template('admin/user_form.html',
                           user=user, roles=roles,
                           all_permissions=all_permissions)


@admin_bp.route('/users/<int:user_id>/toggle', methods=['POST'])
@login_required
@admin_required
def toggle_user(user_id):
    user = User.query.get_or_404(user_id)
    if user.id == current_user.id:
        flash('لا يمكنك تعطيل حسابك الخاص.', 'danger')
    else:
        user.is_active = not user.is_active
        db.session.commit()
        status = 'مفعّل' if user.is_active else 'معطّل'
        flash(f'تم تغيير حالة المستخدم إلى: {status}.', 'success')
    return redirect(url_for('admin.users_list'))


@admin_bp.route('/users/<int:user_id>/delete', methods=['POST'])
@login_required
@admin_required
def delete_user(user_id):
    user = User.query.get_or_404(user_id)
    if user.id == current_user.id:
        flash('لا يمكنك حذف حسابك الخاص.', 'danger')
    else:
        db.session.delete(user)
        db.session.commit()
        flash('تم حذف المستخدم.', 'success')
    return redirect(url_for('admin.users_list'))


# ─────────────────────────────────────────────────────────────────────────────
#  ROLE MANAGEMENT
# ─────────────────────────────────────────────────────────────────────────────

@admin_bp.route('/roles')
@login_required
@admin_required
def roles_list():
    roles = Role.query.all()
    return render_template('admin/roles_list.html', roles=roles)


@admin_bp.route('/roles/create', methods=['GET', 'POST'])
@login_required
@admin_required
def create_role():
    all_permissions = Permission.query.order_by(Permission.category, Permission.name).all()
    if request.method == 'POST':
        name        = request.form.get('name', '').strip()
        label       = request.form.get('label', '').strip()
        description = request.form.get('description', '').strip()
        perm_ids    = request.form.getlist('permissions', type=int)

        if not name or not label:
            flash('الاسم والتسمية مطلوبان.', 'danger')
            return render_template('admin/role_form.html',
                                   all_permissions=all_permissions)

        if Role.query.filter_by(name=name).first():
            flash('اسم الدور مستخدم بالفعل.', 'danger')
            return render_template('admin/role_form.html',
                                   all_permissions=all_permissions)

        role = Role(name=name, label=label, description=description)
        role.permissions = Permission.query.filter(Permission.id.in_(perm_ids)).all()
        db.session.add(role)
        db.session.commit()
        flash('تم إنشاء الدور بنجاح.', 'success')
        return redirect(url_for('admin.roles_list'))

    return render_template('admin/role_form.html',
                           all_permissions=all_permissions, role=None)


@admin_bp.route('/roles/<int:role_id>/edit', methods=['GET', 'POST'])
@login_required
@admin_required
def edit_role(role_id):
    role = Role.query.get_or_404(role_id)
    all_permissions = Permission.query.order_by(Permission.category, Permission.name).all()

    if request.method == 'POST':
        role.label       = request.form.get('label', role.label).strip()
        role.description = request.form.get('description', '').strip()
        perm_ids         = request.form.getlist('permissions', type=int)
        role.permissions = Permission.query.filter(Permission.id.in_(perm_ids)).all()
        db.session.commit()
        flash('تم تحديث الدور بنجاح.', 'success')
        return redirect(url_for('admin.roles_list'))

    return render_template('admin/role_form.html',
                           role=role, all_permissions=all_permissions)


# ─────────────────────────────────────────────────────────────────────────────
#  ACADEMIC YEARS
# ─────────────────────────────────────────────────────────────────────────────

@admin_bp.route('/academic-years')
@login_required
@admin_required
def academic_years():
    from app.models import AcademicYear
    years = AcademicYear.query.order_by(AcademicYear.start_date.desc()).all()
    return render_template('admin/academic_years.html', years=years)


@admin_bp.route('/academic-years/create', methods=['POST'])
@login_required
@admin_required
def create_academic_year():
    from app.models import AcademicYear
    from datetime import datetime as dt
    name       = request.form.get('name', '').strip()
    start_date = request.form.get('start_date')
    end_date   = request.form.get('end_date')
    is_current = bool(request.form.get('is_current'))

    if not name or not start_date or not end_date:
        flash('جميع الحقول مطلوبة.', 'danger')
        return redirect(url_for('admin.academic_years'))

    if is_current:
        AcademicYear.query.update({'is_current': False})

    year = AcademicYear(
        name=name,
        start_date=dt.strptime(start_date, '%Y-%m-%d').date(),
        end_date=dt.strptime(end_date, '%Y-%m-%d').date(),
        is_current=is_current
    )
    db.session.add(year)
    db.session.commit()
    flash('تم إنشاء العام الدراسي بنجاح.', 'success')
    return redirect(url_for('admin.academic_years'))


# ─────────────────────────────────────────────────────────────────────────────
#  SETTINGS PAGE
# ─────────────────────────────────────────────────────────────────────────────

@admin_bp.route('/settings')
@login_required
@admin_required
def settings():
    return render_template('admin/settings.html')
