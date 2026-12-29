import re
from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from werkzeug.security import check_password_hash, generate_password_hash
from .db import get_db
from .security import login_required, validate_csrf
profile_bp=Blueprint('profile',__name__,url_prefix='/profile')
EMAIL_PATTERN=re.compile(r'^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$')
def valid_email(email):
    if len(email)>254 or not EMAIL_PATTERN.fullmatch(email):
        return False
    local,domain=email.rsplit('@',1)
    return len(local)<=64 and '..' not in email and not local.startswith('.') and not local.endswith('.') and not domain.startswith('-') and not domain.endswith('-')
@profile_bp.route('/',methods=['GET','POST'])
@login_required
def index():
    db=get_db(); user=db.execute('SELECT id,name,email,password_hash FROM users WHERE id=?',(session['user_id'],)).fetchone()
    if request.method=='POST':
        validate_csrf(); name=request.form.get('name','').strip(); email=request.form.get('email','').strip().lower()
        if not 2<=len(name)<=80 or not valid_email(email):
            flash('Enter a valid name and email address.','error'); return render_template('profile/index.html',user=user),400
        duplicate=db.execute('SELECT id FROM users WHERE email=? AND id<>?',(email,session['user_id'])).fetchone()
        if duplicate: flash('That email is already in use.','error'); return render_template('profile/index.html',user=user),400
        db.execute('UPDATE users SET name=?,email=? WHERE id=?',(name,email,session['user_id'])); db.commit(); session['user_name']=name
        flash('Profile updated.','success'); return redirect(url_for('profile.index'))
    return render_template('profile/index.html',user=user)
@profile_bp.route('/password',methods=['POST'])
@login_required
def change_password():
    validate_csrf(); db=get_db(); user=db.execute('SELECT password_hash FROM users WHERE id=?',(session['user_id'],)).fetchone()
    current=request.form.get('current_password',''); new=request.form.get('new_password',''); confirm=request.form.get('confirm_password','')
    if not check_password_hash(user['password_hash'],current):
        flash('Current password is incorrect.','error'); return redirect(url_for('profile.index'))
    if len(new)<10:
        flash('New password must contain at least 10 characters.','error'); return redirect(url_for('profile.index'))
    if new!=confirm:
        flash('New password and confirmation do not match.','error'); return redirect(url_for('profile.index'))
    if check_password_hash(user['password_hash'],new):
        flash('Choose a password different from your current password.','error'); return redirect(url_for('profile.index'))
    db.execute('UPDATE users SET password_hash=? WHERE id=?',(generate_password_hash(new),session['user_id'])); db.commit()
    flash('Password changed successfully.','success'); return redirect(url_for('profile.index'))
