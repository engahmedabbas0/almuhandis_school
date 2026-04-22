"""
Al-Muhandis – Database seeder
Run once after creating tables to populate roles, permissions, and admin user.
Usage:  flask seed
"""
import click
from flask.cli import with_appcontext
from app.models import db, Role, Permission, User


ALL_PERMISSIONS = [
    # Students
    ('view_students',    'عرض الطلاب',            'الطلاب'),
    ('add_student',      'إضافة طالب',             'الطلاب'),
    ('edit_student',     'تعديل بيانات طالب',      'الطلاب'),
    ('delete_student',   'حذف طالب',               'الطلاب'),
    # Fees
    ('manage_fees',      'إدارة الرسوم الدراسية',  'المالية'),
    ('record_payments',  'تسجيل المدفوعات',         'المالية'),
    ('manage_revenues',  'إدارة الإيرادات',         'المالية'),
    ('manage_expenses',  'إدارة المصروفات',         'المالية'),
    # Employees
    ('manage_employees', 'إدارة الموظفين',          'الموارد البشرية'),
    ('manage_salaries',  'إدارة الرواتب',           'الموارد البشرية'),
    # Attendance & Grades
    ('take_attendance',  'تسجيل الحضور والغياب',   'الأكاديمي'),
    ('enter_grades',     'إدخال الدرجات',           'الأكاديمي'),
    # Reports & Settings
    ('view_reports',     'عرض التقارير',            'التقارير'),
    ('manage_notifications', 'إدارة الإشعارات',    'النظام'),
    ('manage_settings',  'إدارة الإعدادات',         'النظام'),
    ('manage_users',     'إدارة المستخدمين',        'النظام'),
]

ROLE_PRESETS = {
    'admin': {
        'label': 'مسؤول النظام',
        'description': 'صلاحيات كاملة على جميع الأقسام',
        'is_admin': True,
        'permissions': [],  # Admin bypasses permission checks
    },
    'accountant': {
        'label': 'محاسب',
        'description': 'يُدير الرسوم والإيرادات والمصروفات',
        'is_admin': False,
        'permissions': ['view_students', 'manage_fees', 'record_payments',
                        'manage_revenues', 'manage_expenses', 'view_reports'],
    },
    'teacher': {
        'label': 'معلم',
        'description': 'يُسجّل الحضور ويُدخل الدرجات',
        'is_admin': False,
        'permissions': ['view_students', 'take_attendance', 'enter_grades'],
    },
    'hr': {
        'label': 'موارد بشرية',
        'description': 'يُدير بيانات الموظفين والرواتب',
        'is_admin': False,
        'permissions': ['manage_employees', 'manage_salaries', 'view_reports'],
    },
    'reception': {
        'label': 'موظف استقبال',
        'description': 'يُدير بيانات الطلاب والإشعارات',
        'is_admin': False,
        'permissions': ['view_students', 'add_student', 'edit_student',
                        'manage_notifications'],
    },
}


def seed_database():
    """Seed roles, permissions, and default admin account."""

    click.echo('── Seeding permissions...')
    perm_map = {}
    for name, label, category in ALL_PERMISSIONS:
        p = Permission.query.filter_by(name=name).first()
        if not p:
            p = Permission(name=name, label=label, category=category)
            db.session.add(p)
            db.session.flush()
        perm_map[name] = p

    click.echo('── Seeding roles...')
    role_map = {}
    for role_name, info in ROLE_PRESETS.items():
        r = Role.query.filter_by(name=role_name).first()
        if not r:
            r = Role(
                name=role_name,
                label=info['label'],
                description=info['description'],
                is_admin=info['is_admin'],
            )
            db.session.add(r)
            db.session.flush()
        r.permissions = [perm_map[p] for p in info['permissions'] if p in perm_map]
        role_map[role_name] = r

    click.echo('── Seeding admin user...')
    admin_role = role_map['admin']
    admin = User.query.filter_by(username='admin').first()
    if not admin:
        admin = User(
            username='admin',
            email='admin@almuhandis.iq',
            full_name='مسؤول النظام',
            role=admin_role,
            is_active=True,
        )
        admin.set_password('Admin@1234')
        db.session.add(admin)
        click.echo('   Created admin / Admin@1234')
    else:
        click.echo('   Admin user already exists.')

    db.session.commit()
    click.echo('✓ Database seeded successfully.')


def register_commands(app):
    @app.cli.command('seed')
    @with_appcontext
    def seed_cmd():
        """Seed the database with initial data."""
        seed_database()
        seed_exam_types()
        seed_default_categories()
        click.echo('✓ Full seed complete (roles, permissions, admin, exam types, categories).')

    @app.cli.command('create-db')
    @with_appcontext
    def create_db_cmd():
        """Create all database tables."""
        db.create_all()
        click.echo('✓ Tables created.')

    @app.cli.command('reset-db')
    @with_appcontext
    def reset_db_cmd():
        """Drop and recreate all tables (DANGEROUS)."""
        if click.confirm('⚠️  This will DELETE all data. Continue?'):
            db.drop_all()
            db.create_all()
            seed_database()
            seed_exam_types()
            seed_default_categories()
            click.echo('✓ Database reset and seeded.')
