from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from werkzeug.security import check_password_hash, generate_password_hash
from .db import get_db
from .security import login_required, validate_csrf
profile_bp=Blueprint('profile',__name__,url_prefix='/profile')
@profile_bp.route('/',methods=['GET','POST'])
@login_required
def index():
    db=get_db(); user=db.execute('SELECT id,name,email,password_hash FROM users WHERE id=?',(session['user_id'],)).fetchone()
    if request.method=='POST':
        validate_csrf(); name=request.form.get('name','').strip(); email=request.form.get('email','').strip().lower()
        if not 2<=len(name)<=80 or '@' not in email or len(email)>254:
            flash('Enter a valid name and email address.','error'); return render_template('profile/index.html',user=user),400
        duplicate=db.execute('SELECT id FROM users WHERE email=? AND id<>?',(email,session['user_id'])).fetchone()
        if duplicate: flash('That email is already in use.','error'); return render_template('profile/index.html',user=user),400
        db.execute('UPDATE users SET name=?,email=? WHERE id=?',(name,email,session['user_id'])); db.commit(); session['user_name']=name
        flash('Profile updated.','success'); return redirect(url_for('profile.index'))
    return render_template('profile/index.html',user=user)
@profile_bp.post('/delete-account')
@login_required
def delete_account():
    validate_csrf(); db=get_db()
    user=db.execute('SELECT password_hash FROM users WHERE id=?',(session['user_id'],)).fetchone()
    password=request.form.get('current_password','')
    confirmation=request.form.get('confirmation','')
    if not check_password_hash(user['password_hash'],password) or confirmation!='DELETE':
        flash('Account deletion requires your current password and the exact confirmation word.','error')
        return redirect(url_for('profile.index'))
    db.execute('DELETE FROM users WHERE id=?',(session['user_id'],)); db.commit()
    session.clear()
    flash('Your account and associated data have been deleted.','success')
    return redirect(url_for('auth.login'))
@profile_bp.route('/password',methods=['POST'])
@login_required
def change_password():
    validate_csrf(); db=get_db(); user=db.execute('SELECT password_hash FROM users WHERE id=?',(session['user_id'],)).fetchone()
    current=request.form.get('current_password',''); new=request.form.get('new_password','')
    if not check_password_hash(user['password_hash'],current) or len(new)<8:
        flash('Current password is incorrect or the new password is too short.','error'); return redirect(url_for('profile.index'))
    db.execute('UPDATE users SET password_hash=? WHERE id=?',(generate_password_hash(new),session['user_id'])); db.commit()
    flash('Password changed successfully.','success'); return redirect(url_for('profile.index'))
