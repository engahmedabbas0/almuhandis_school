"""
Al-Muhandis School Management System
Application Factory
"""
import os
from flask import Flask
from flask_login import LoginManager
from flask_migrate import Migrate

from app.models import db, bcrypt, User
from config.settings import config

login_manager = LoginManager()
migrate = Migrate()


def create_app(config_name=None):
    """Application factory."""
    if config_name is None:
        config_name = os.environ.get('FLASK_ENV', 'development')

    app = Flask(__name__)
    app.config.from_object(config[config_name])
    config[config_name].init_app(app)

    # ── Extensions ────────────────────────────────────────────────────────────
    db.init_app(app)
    bcrypt.init_app(app)
    migrate.init_app(app, db)
    login_manager.init_app(app)

    login_manager.login_view = 'auth.login'
    login_manager.login_message = 'يرجى تسجيل الدخول للوصول إلى هذه الصفحة.'
    login_manager.login_message_category = 'warning'

    @login_manager.user_loader
    def load_user(user_id):
        return User.query.get(int(user_id))

    # ── Blueprints ────────────────────────────────────────────────────────────
    from app.blueprints.auth import auth_bp
    from app.blueprints.admin import admin_bp
    from app.blueprints.students import students_bp
    from app.blueprints.employees import employees_bp
    from app.blueprints.fees import fees_bp
    from app.blueprints.attendance import attendance_bp
    from app.blueprints.grades import grades_bp
    from app.blueprints.reports import reports_bp
    from app.blueprints.notifications import notifications_bp
    from app.blueprints.salaries import salaries_bp
    from app.blueprints.finances import finances_bp
    from app.blueprints.sections import sections_bp
    from app.blueprints.schedules import schedules_bp
    from app.blueprints.evaluations import evaluations_bp
    from app.blueprints.audit import audit_bp

    app.register_blueprint(auth_bp,          url_prefix='/auth')
    app.register_blueprint(admin_bp,         url_prefix='/admin')
    app.register_blueprint(students_bp,      url_prefix='/students')
    app.register_blueprint(employees_bp,     url_prefix='/employees')
    app.register_blueprint(fees_bp,          url_prefix='/fees')
    app.register_blueprint(attendance_bp,    url_prefix='/attendance')
    app.register_blueprint(grades_bp,        url_prefix='/grades')
    app.register_blueprint(reports_bp,       url_prefix='/reports')
    app.register_blueprint(notifications_bp, url_prefix='/notifications')
    app.register_blueprint(salaries_bp,      url_prefix='/salaries')
    app.register_blueprint(finances_bp,      url_prefix='/finances')
    app.register_blueprint(sections_bp,      url_prefix='/sections')
    app.register_blueprint(schedules_bp,     url_prefix='/schedules')
    app.register_blueprint(evaluations_bp,   url_prefix='/evaluations')
    app.register_blueprint(audit_bp,         url_prefix='/audit')

    # ── Jinja2 globals ────────────────────────────────────────────────────────
    app.jinja_env.globals.update(enumerate=enumerate, zip=zip, len=len)

    # ── Root redirect ─────────────────────────────────────────────────────────
    from flask import redirect, url_for
    @app.route('/')
    def index():
        return redirect(url_for('auth.login'))

    # ── Context processors ────────────────────────────────────────────────────
    @app.context_processor
    def inject_globals():
        from flask_login import current_user
        from datetime import date, datetime
        unread_count = 0
        if current_user.is_authenticated:
            from app.models import Notification, NotificationRead
            read_ids = db.session.query(NotificationRead.notification_id)\
                         .filter_by(user_id=current_user.id).subquery()
            unread_count = Notification.query\
                .filter(Notification.id.notin_(read_ids))\
                .count()
        return dict(
            unread_notifications=unread_count,
            today=date.today(),
            now=datetime.utcnow(),
        )

    # ── Error handlers ────────────────────────────────────────────────────────
    @app.errorhandler(403)
    def forbidden(e):
        from flask import render_template
        return render_template('shared/403.html'), 403

    @app.errorhandler(404)
    def not_found(e):
        from flask import render_template
        return render_template('shared/404.html'), 404

    @app.errorhandler(500)
    def server_error(e):
        from flask import render_template
        return render_template('shared/500.html'), 500

    # ── Upload folder ─────────────────────────────────────────────────────────
    uploads_dir = os.path.join(app.root_path, 'static', 'uploads')
    os.makedirs(uploads_dir, exist_ok=True)

    return app
