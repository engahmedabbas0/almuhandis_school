"""Al-Muhandis – Notifications Blueprint"""
from flask import Blueprint, render_template, redirect, url_for, flash, request, jsonify
from flask_login import login_required, current_user
from app.models import db, Notification, NotificationRead
from app.utils.decorators import permission_required

notifications_bp = Blueprint('notifications', __name__,
                              template_folder='../../templates/notifications')


@notifications_bp.route('/')
@login_required
def index():
    page  = request.args.get('page', 1, type=int)
    notifs = Notification.query.order_by(Notification.created_at.desc())\
                               .paginate(page=page, per_page=20, error_out=False)
    # Mark all as read for current user
    for n in notifs.items:
        exists = NotificationRead.query.filter_by(
            notification_id=n.id, user_id=current_user.id).first()
        if not exists:
            db.session.add(NotificationRead(
                notification_id=n.id, user_id=current_user.id))
    db.session.commit()
    return render_template('notifications/index.html', notifs=notifs)


@notifications_bp.route('/create', methods=['GET', 'POST'])
@login_required
@permission_required('manage_notifications')
def create():
    if request.method == 'POST':
        n = Notification(
            title       = request.form.get('title', '').strip(),
            body        = request.form.get('body', '').strip(),
            ntype       = request.form.get('ntype', 'announcement'),
            target_role = request.form.get('target_role', '') or None,
            created_by  = current_user.id,
        )
        db.session.add(n)
        db.session.commit()
        flash('تم إرسال الإشعار بنجاح.', 'success')
        return redirect(url_for('notifications.index'))
    return render_template('notifications/form.html')


@notifications_bp.route('/delete/<int:nid>', methods=['POST'])
@login_required
@permission_required('manage_notifications')
def delete(nid):
    n = Notification.query.get_or_404(nid)
    db.session.delete(n)
    db.session.commit()
    flash('تم حذف الإشعار.', 'success')
    return redirect(url_for('notifications.index'))
