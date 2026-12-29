import secrets
from functools import wraps
from flask import session, redirect, url_for, request, abort
def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if not session.get('user_id'): return redirect(url_for('auth.login', next=request.path))
        return view(*args, **kwargs)
    return wrapped
def csrf_token():
    if '_csrf_token' not in session: session['_csrf_token'] = secrets.token_urlsafe(32)
    return session['_csrf_token']
def validate_csrf():
    token = request.form.get('_csrf_token', '')
    if not token or not secrets.compare_digest(token, session.get('_csrf_token', '')): abort(400, description='Invalid form security token. Refresh and try again.')
