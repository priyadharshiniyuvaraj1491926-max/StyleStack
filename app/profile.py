import re
from flask import Blueprint, render_template, request, redirect, url_for, flash, session, jsonify, make_response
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
    counts={table:db.execute('SELECT COUNT(*) AS total FROM '+table+' WHERE user_id=?',(session['user_id'],)).fetchone()['total'] for table in ('clothing_items','outfits','wishlist')}
    if request.method=='POST':
        validate_csrf(); name=request.form.get('name','').strip(); email=request.form.get('email','').strip().lower()
        if not 2<=len(name)<=80 or not valid_email(email):
            flash('Enter a valid name and email address.','error'); return render_template('profile/index.html',user=user,counts=counts),400
        duplicate=db.execute('SELECT id FROM users WHERE email=? AND id<>?',(email,session['user_id'])).fetchone()
        if duplicate: flash('That email is already in use.','error'); return render_template('profile/index.html',user=user),400
        db.execute('UPDATE users SET name=?,email=? WHERE id=?',(name,email,session['user_id'])); db.commit(); session['user_name']=name
        flash('Profile updated.','success'); return redirect(url_for('profile.index'))
    return render_template('profile/index.html',user=user,counts=counts)
@profile_bp.get('/export.json')
@login_required
def export_data():
    db=get_db(); user_id=session['user_id']
    user=db.execute('SELECT name,email,created_at FROM users WHERE id=?',(user_id,)).fetchone()
    wardrobe=db.execute('SELECT name,item_type,category,colour,season,notes,created_at FROM clothing_items WHERE user_id=? ORDER BY id',(user_id,)).fetchall()
    wishlist=db.execute('SELECT name,notes,created_at FROM wishlist WHERE user_id=? ORDER BY id',(user_id,)).fetchall()
    outfits=db.execute('SELECT id,name,notes,created_at FROM outfits WHERE user_id=? ORDER BY id',(user_id,)).fetchall()
    outfit_data=[]
    for outfit in outfits:
        pieces=db.execute('SELECT c.name,c.item_type,c.category,c.colour FROM outfit_items oi JOIN clothing_items c ON c.id=oi.clothing_item_id WHERE oi.outfit_id=? AND c.user_id=? ORDER BY c.name',(outfit['id'],user_id)).fetchall()
        outfit_data.append({'name':outfit['name'],'notes':outfit['notes'],'created_at':outfit['created_at'],'items':[dict(piece) for piece in pieces]})
    payload={'profile':dict(user),'wardrobe':[dict(row) for row in wardrobe],'outfits':outfit_data,'wishlist':[dict(row) for row in wishlist]}
    response=make_response(jsonify(payload))
    response.headers['Content-Disposition']='attachment; filename=stylestack-personal-data.json'
    return response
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
