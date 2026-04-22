"""
Al-Muhandis – Management Script
Provides a rich shell context and extra management commands.
Usage: python manage.py shell | python manage.py routes
"""
import os
from flask.cli import FlaskGroup
from app import create_app
from app.utils.seeder import register_commands

app = create_app(os.environ.get('FLASK_ENV', 'development'))
register_commands(app)


@app.shell_context_processor
def make_shell_context():
    """Expose models in flask shell for quick debugging."""
    from app.models import (db, User, Role, Permission, Student, Employee,
                              Section, Grade, AcademicYear, Subject,
                              FeeRecord, FeeInstallment, FeeType,
                              Revenue, Expense, SalaryRecord,
                              StudentAttendance, ExamResult, Notification)
    return dict(
        db=db,
        User=User, Role=Role, Permission=Permission,
        Student=Student, Employee=Employee,
        Section=Section, Grade=Grade, AcademicYear=AcademicYear,
        Subject=Subject, FeeRecord=FeeRecord, FeeInstallment=FeeInstallment,
        FeeType=FeeType, Revenue=Revenue, Expense=Expense,
        SalaryRecord=SalaryRecord, StudentAttendance=StudentAttendance,
        ExamResult=ExamResult, Notification=Notification,
    )


if __name__ == '__main__':
    app.run()
