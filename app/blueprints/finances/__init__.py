"""
Al-Muhandis – Finances Blueprint
Handles: Revenues, Expenses, Categories, Monthly/Annual summaries
"""
from flask import (Blueprint, render_template, redirect, url_for,
                   flash, request, jsonify)
from flask_login import login_required, current_user
from sqlalchemy import func, extract
from datetime import date, datetime as dt

from app.models import (db, Revenue, RevenueCategory,
                         Expense, ExpenseCategory)
from app.utils.decorators import permission_required, any_permission_required
from app.utils.helpers import save_uploaded_file

finances_bp = Blueprint('finances', __name__,
                          template_folder='../../templates/finances')

ARABIC_MONTHS = [
    '', 'يناير', 'فبراير', 'مارس', 'أبريل', 'مايو', 'يونيو',
    'يوليو', 'أغسطس', 'سبتمبر', 'أكتوبر', 'نوفمبر', 'ديسمبر'
]


# ─────────────────────────────────────────────────────────────────────────────
#  OVERVIEW DASHBOARD
# ─────────────────────────────────────────────────────────────────────────────

@finances_bp.route('/')
@login_required
@any_permission_required('manage_revenues', 'manage_expenses')
def index():
    today = date.today()
    year  = request.args.get('year', today.year, type=int)
    month = request.args.get('month', type=int)

    rev_q = db.session.query(
        func.coalesce(func.sum(Revenue.amount), 0).label('total')
    ).filter(extract('year', Revenue.date) == year)

    exp_q = db.session.query(
        func.coalesce(func.sum(Expense.amount), 0).label('total')
    ).filter(extract('year', Expense.date) == year)

    if month:
        rev_q = rev_q.filter(extract('month', Revenue.date) == month)
        exp_q = exp_q.filter(extract('month', Expense.date) == month)

    total_rev = float(rev_q.scalar() or 0)
    total_exp = float(exp_q.scalar() or 0)

    # Monthly breakdown for chart (full year)
    monthly_rev = {r.m: float(r.total) for r in
                   db.session.query(
                       extract('month', Revenue.date).label('m'),
                       func.sum(Revenue.amount).label('total')
                   ).filter(extract('year', Revenue.date) == year)
                   .group_by('m').all()}

    monthly_exp = {r.m: float(r.total) for r in
                   db.session.query(
                       extract('month', Expense.date).label('m'),
                       func.sum(Expense.amount).label('total')
                   ).filter(extract('year', Expense.date) == year)
                   .group_by('m').all()}

    chart_rev = [monthly_rev.get(m, 0) for m in range(1, 13)]
    chart_exp = [monthly_exp.get(m, 0) for m in range(1, 13)]

    # Recent transactions
    recent_rev = Revenue.query.order_by(Revenue.date.desc()).limit(5).all()
    recent_exp = Expense.query.order_by(Expense.date.desc()).limit(5).all()

    return render_template('finances/index.html',
                           total_rev=total_rev, total_exp=total_exp,
                           balance=total_rev - total_exp,
                           chart_rev=chart_rev, chart_exp=chart_exp,
                           recent_rev=recent_rev, recent_exp=recent_exp,
                           year=year, month=month,
                           arabic_months=ARABIC_MONTHS)


# ─────────────────────────────────────────────────────────────────────────────
#  REVENUES
# ─────────────────────────────────────────────────────────────────────────────

@finances_bp.route('/revenues')
@login_required
@permission_required('manage_revenues')
def revenues():
    page   = request.args.get('page', 1, type=int)
    year   = request.args.get('year', date.today().year, type=int)
    month  = request.args.get('month', type=int)
    cat_id = request.args.get('category_id', type=int)

    query = Revenue.query.filter(extract('year', Revenue.date) == year)
    if month:
        query = query.filter(extract('month', Revenue.date) == month)
    if cat_id:
        query = query.filter_by(category_id=cat_id)

    revenues   = query.order_by(Revenue.date.desc()).paginate(page=page, per_page=20)
    categories = RevenueCategory.query.all()
    total      = query.with_entities(func.sum(Revenue.amount)).scalar() or 0

    return render_template('finances/revenues.html',
                           revenues=revenues, categories=categories,
                           total=float(total), year=year, month=month,
                           cat_id=cat_id, arabic_months=ARABIC_MONTHS)


@finances_bp.route('/revenues/create', methods=['GET', 'POST'])
@login_required
@permission_required('manage_revenues')
def create_revenue():
    categories = RevenueCategory.query.all()
    if request.method == 'POST':
        date_str = request.form.get('date')
        rev = Revenue(
            category_id = request.form.get('category_id', type=int),
            amount      = float(request.form.get('amount', 0)),
            description = request.form.get('description', '').strip(),
            date        = dt.strptime(date_str, '%Y-%m-%d').date() if date_str else date.today(),
            recorded_by = current_user.id,
        )
        db.session.add(rev)
        db.session.commit()
        flash('تم تسجيل الإيراد بنجاح.', 'success')
        return redirect(url_for('finances.revenues'))
    return render_template('finances/revenue_form.html',
                           categories=categories, record=None)


@finances_bp.route('/revenues/<int:rev_id>/edit', methods=['GET', 'POST'])
@login_required
@permission_required('manage_revenues')
def edit_revenue(rev_id):
    rev        = Revenue.query.get_or_404(rev_id)
    categories = RevenueCategory.query.all()
    if request.method == 'POST':
        date_str = request.form.get('date')
        rev.category_id = request.form.get('category_id', type=int)
        rev.amount      = float(request.form.get('amount', rev.amount))
        rev.description = request.form.get('description', '').strip()
        if date_str:
            rev.date = dt.strptime(date_str, '%Y-%m-%d').date()
        db.session.commit()
        flash('تم تحديث الإيراد.', 'success')
        return redirect(url_for('finances.revenues'))
    return render_template('finances/revenue_form.html',
                           categories=categories, record=rev)


@finances_bp.route('/revenues/<int:rev_id>/delete', methods=['POST'])
@login_required
@permission_required('manage_revenues')
def delete_revenue(rev_id):
    rev = Revenue.query.get_or_404(rev_id)
    db.session.delete(rev)
    db.session.commit()
    flash('تم حذف الإيراد.', 'success')
    return redirect(url_for('finances.revenues'))


# ─────────────────────────────────────────────────────────────────────────────
#  EXPENSES
# ─────────────────────────────────────────────────────────────────────────────

@finances_bp.route('/expenses')
@login_required
@permission_required('manage_expenses')
def expenses():
    page   = request.args.get('page', 1, type=int)
    year   = request.args.get('year', date.today().year, type=int)
    month  = request.args.get('month', type=int)
    cat_id = request.args.get('category_id', type=int)

    query = Expense.query.filter(extract('year', Expense.date) == year)
    if month:
        query = query.filter(extract('month', Expense.date) == month)
    if cat_id:
        query = query.filter_by(category_id=cat_id)

    expenses   = query.order_by(Expense.date.desc()).paginate(page=page, per_page=20)
    categories = ExpenseCategory.query.all()
    total      = query.with_entities(func.sum(Expense.amount)).scalar() or 0

    return render_template('finances/expenses.html',
                           expenses=expenses, categories=categories,
                           total=float(total), year=year, month=month,
                           cat_id=cat_id, arabic_months=ARABIC_MONTHS)


@finances_bp.route('/expenses/create', methods=['GET', 'POST'])
@login_required
@permission_required('manage_expenses')
def create_expense():
    categories = ExpenseCategory.query.all()
    if request.method == 'POST':
        date_str = request.form.get('date')
        receipt  = None
        if 'receipt' in request.files and request.files['receipt'].filename:
            receipt = save_uploaded_file(request.files['receipt'], 'receipts')
        exp = Expense(
            category_id = request.form.get('category_id', type=int),
            amount      = float(request.form.get('amount', 0)),
            description = request.form.get('description', '').strip(),
            date        = dt.strptime(date_str, '%Y-%m-%d').date() if date_str else date.today(),
            approved_by = current_user.id,
            receipt     = receipt,
        )
        db.session.add(exp)
        db.session.commit()
        flash('تم تسجيل المصروف بنجاح.', 'success')
        return redirect(url_for('finances.expenses'))
    return render_template('finances/expense_form.html',
                           categories=categories, record=None)


@finances_bp.route('/expenses/<int:exp_id>/edit', methods=['GET', 'POST'])
@login_required
@permission_required('manage_expenses')
def edit_expense(exp_id):
    exp        = Expense.query.get_or_404(exp_id)
    categories = ExpenseCategory.query.all()
    if request.method == 'POST':
        date_str = request.form.get('date')
        exp.category_id = request.form.get('category_id', type=int)
        exp.amount      = float(request.form.get('amount', exp.amount))
        exp.description = request.form.get('description', '').strip()
        if date_str:
            exp.date = dt.strptime(date_str, '%Y-%m-%d').date()
        db.session.commit()
        flash('تم تحديث المصروف.', 'success')
        return redirect(url_for('finances.expenses'))
    return render_template('finances/expense_form.html',
                           categories=categories, record=exp)


@finances_bp.route('/expenses/<int:exp_id>/delete', methods=['POST'])
@login_required
@permission_required('manage_expenses')
def delete_expense(exp_id):
    exp = Expense.query.get_or_404(exp_id)
    db.session.delete(exp)
    db.session.commit()
    flash('تم حذف المصروف.', 'success')
    return redirect(url_for('finances.expenses'))


# ─────────────────────────────────────────────────────────────────────────────
#  CATEGORIES
# ─────────────────────────────────────────────────────────────────────────────

@finances_bp.route('/categories', methods=['GET', 'POST'])
@login_required
@any_permission_required('manage_revenues', 'manage_expenses')
def categories():
    if request.method == 'POST':
        ctype = request.form.get('type')
        name  = request.form.get('name', '').strip()
        if not name:
            flash('الاسم مطلوب.', 'danger')
        else:
            if ctype == 'revenue':
                if not RevenueCategory.query.filter_by(name=name).first():
                    db.session.add(RevenueCategory(name=name))
                    db.session.commit()
                    flash('تمت إضافة فئة الإيراد.', 'success')
            else:
                if not ExpenseCategory.query.filter_by(name=name).first():
                    db.session.add(ExpenseCategory(name=name))
                    db.session.commit()
                    flash('تمت إضافة فئة المصروف.', 'success')
        return redirect(url_for('finances.categories'))

    rev_cats = RevenueCategory.query.all()
    exp_cats = ExpenseCategory.query.all()
    return render_template('finances/categories.html',
                           rev_cats=rev_cats, exp_cats=exp_cats)


@finances_bp.route('/categories/<string:ctype>/<int:cat_id>/delete', methods=['POST'])
@login_required
@any_permission_required('manage_revenues', 'manage_expenses')
def delete_category(ctype, cat_id):
    if ctype == 'revenue':
        cat = RevenueCategory.query.get_or_404(cat_id)
    else:
        cat = ExpenseCategory.query.get_or_404(cat_id)
    db.session.delete(cat)
    db.session.commit()
    flash('تم حذف الفئة.', 'success')
    return redirect(url_for('finances.categories'))
