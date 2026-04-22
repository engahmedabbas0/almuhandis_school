"""
Al-Muhandis – Permission decorators and helpers
"""
from functools import wraps
from flask import abort, flash, redirect, url_for
from flask_login import current_user


def permission_required(perm_name):
    """Decorator: abort 403 unless current user has the given permission."""
    def decorator(f):
        @wraps(f)
        def wrapped(*args, **kwargs):
            if not current_user.is_authenticated:
                return redirect(url_for('auth.login'))
            if not current_user.has_permission(perm_name):
                abort(403)
            return f(*args, **kwargs)
        return wrapped
    return decorator


def admin_required(f):
    """Decorator: only Admins may access this route."""
    @wraps(f)
    def wrapped(*args, **kwargs):
        if not current_user.is_authenticated:
            return redirect(url_for('auth.login'))
        if not (current_user.role and current_user.role.is_admin):
            abort(403)
        return f(*args, **kwargs)
    return wrapped


def any_permission_required(*perm_names):
    """Decorator: abort 403 unless user has at least one of the given permissions."""
    def decorator(f):
        @wraps(f)
        def wrapped(*args, **kwargs):
            if not current_user.is_authenticated:
                return redirect(url_for('auth.login'))
            if not any(current_user.has_permission(p) for p in perm_names):
                abort(403)
            return f(*args, **kwargs)
        return wrapped
    return decorator
