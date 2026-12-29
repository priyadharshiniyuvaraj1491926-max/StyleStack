from datetime import datetime, timedelta, timezone
from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from werkzeug.security import generate_password_hash, check_password_hash
from .db import get_db
from .security import csrf_token, validate_csrf
auth_bp = Blueprint('auth', __name__, url_prefix='/auth')
@auth_bp.app_context_processor
def inject_csrf(): return {'csrf_token':csrf_token}
@auth_bp.route('/register', methods=['GET','POST'])
def register():
    if request.method == 'GET': return render_template('auth/register.html')
    validate_csrf()
    name=request.form.get('name','').strip(); email=request.form.get('email','').strip().lower(); password=request.form.get('password','')
    errors=[]
    if not 2 <= len(name) <= 80: errors.append('Name must be 2–80 characters.')
    if '@' not in email or len(email)>254: errors.append('Enter a valid email address.')
    if len(password)<10: errors.append('Password must contain at least 10 characters.')
    db=get_db()
    if not errors and db.execute('SELECT id FROM users WHERE email=?',(email,)).fetchone(): errors.append('An account with this email already exists.')
    if errors:
        for error in errors: flash(error,'error')
        return render_template('auth/register.html',name=name,email=email),400
    cur=db.execute('INSERT INTO users(name,email,password_hash) VALUES(?,?,?)',(name,email,generate_password_hash(password))); db.commit()
    session.clear(); session['user_id']=cur.lastrowid; session['user_name']=name; csrf_token()
    return redirect(url_for('wardrobe.index'))
@auth_bp.route('/login', methods=['GET','POST'])
def login():
    if request.method == 'GET': return render_template('auth/login.html')
    validate_csrf(); email=request.form.get('email','').strip().lower(); password=request.form.get('password','')
    db=get_db(); ip=request.remote_addr or 'unknown'; now=datetime.now(timezone.utc)
    attempt=db.execute('SELECT attempts,window_started_at,locked_until FROM login_attempts WHERE ip_address=?',(ip,)).fetchone()
    if attempt and attempt['locked_until'] and datetime.fromisoformat(attempt['locked_until'])>now:
        flash('Too many login attempts. Try again in 15 minutes.','error')
        return render_template('auth/login.html',email=email),429
    if attempt and now-datetime.fromisoformat(attempt['window_started_at'])>timedelta(minutes=15):
        db.execute('DELETE FROM login_attempts WHERE ip_address=?',(ip,)); db.commit(); attempt=None
    user=db.execute('SELECT * FROM users WHERE email=?',(email,)).fetchone()
    if not user or not check_password_hash(user['password_hash'],password):
        if attempt is None:
            db.execute('INSERT INTO login_attempts(ip_address,attempts,window_started_at) VALUES(?,?,?)',(ip,1,now.isoformat()))
        else:
            count=attempt['attempts']+1
            locked=(now+timedelta(minutes=15)).isoformat() if count>=5 else None
            db.execute('UPDATE login_attempts SET attempts=?,locked_until=? WHERE ip_address=?',(count,locked,ip))
        db.commit()
        flash('Email or password is incorrect.','error')
        return render_template('auth/login.html',email=email),401
    db.execute('DELETE FROM login_attempts WHERE ip_address=?',(ip,)); db.commit()
    session.clear(); session['user_id']=user['id']; session['user_name']=user['name']; csrf_token()
    return redirect(url_for('wardrobe.index'))
@auth_bp.post('/logout')
def logout():
    validate_csrf(); session.clear(); csrf_token(); return redirect(url_for('auth.login'))
