from functools import wraps

from flask import flash, g, redirect, request, session, url_for

from .extensions import db
from .models import User


def load_user():
    user_id = session.get('user_id')
    g.user = db.session.get(User, user_id) if user_id else None
    if user_id and g.user is None:
        session.pop('user_id', None)


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if g.user is None:
            flash('Войдите, чтобы выполнить это действие', 'error')
            if request.method == 'GET':
                return redirect(url_for('main.login', next=request.path))
            return redirect(url_for('main.login'))
        return view(*args, **kwargs)
    return wrapped


def is_safe_next(target):
    return bool(target) and target.startswith('/') and not target.startswith('//') and '\\' not in target
