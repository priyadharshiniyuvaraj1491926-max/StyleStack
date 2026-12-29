from flask import Blueprint, render_template, request, redirect, url_for, flash, abort, session
from .db import get_db
from .security import login_required, validate_csrf
outfits_bp=Blueprint('outfits',__name__,url_prefix='/outfits')
@outfits_bp.get('/')
@login_required
def index():
    rows=get_db().execute('SELECT * FROM outfits WHERE user_id=? ORDER BY created_at DESC',(session['user_id'],)).fetchall()
    return render_template('outfits/index.html',outfits=rows)
@outfits_bp.route('/new',methods=['GET','POST'])
@login_required
def new():
    db=get_db(); items=db.execute('SELECT * FROM clothing_items WHERE user_id=? ORDER BY name',(session['user_id'],)).fetchall()
    if request.method=='GET': return render_template('outfits/form.html',items=items)
    validate_csrf(); name=request.form.get('name','').strip(); raw_ids=request.form.getlist('item_ids')
    if not name or len(name)>100 or not raw_ids:
        flash('Enter an outfit name and choose at least one item.','error'); return render_template('outfits/form.html',items=items),400
    try: ids=list({int(value) for value in raw_ids})
    except ValueError: abort(400)
    marks=','.join('?' for _ in ids); owned=db.execute(f'SELECT id FROM clothing_items WHERE user_id=? AND id IN ({marks})',[session['user_id'],*ids]).fetchall()
    if len(owned)!=len(ids): abort(403)
    cur=db.execute('INSERT INTO outfits(user_id,name,notes) VALUES(?,?,?)',(session['user_id'],name,request.form.get('notes','').strip()[:500])); outfit_id=cur.lastrowid
    db.executemany('INSERT INTO outfit_items(outfit_id,clothing_item_id) VALUES(?,?)',[(outfit_id,i) for i in ids]); db.commit()
    flash('Outfit saved.','success'); return redirect(url_for('outfits.index'))
@outfits_bp.post('/<int:outfit_id>/duplicate')
@login_required
def duplicate(outfit_id):
    validate_csrf(); db=get_db()
    original=db.execute('SELECT * FROM outfits WHERE id=? AND user_id=?',(outfit_id,session['user_id'])).fetchone()
    if original is None: abort(404)
    copy_name=original['name'][:93]+' (copy)'
    cur=db.execute('INSERT INTO outfits(user_id,name,notes) VALUES(?,?,?)',(session['user_id'],copy_name,original['notes']))
    new_id=cur.lastrowid
    db.execute('INSERT INTO outfit_items(outfit_id,clothing_item_id) SELECT ?,oi.clothing_item_id FROM outfit_items oi JOIN clothing_items c ON c.id=oi.clothing_item_id WHERE oi.outfit_id=? AND c.user_id=?',(new_id,outfit_id,session['user_id']))
    db.commit(); flash('Outfit duplicated.','success')
    return redirect(url_for('outfits.index'))
@outfits_bp.post('/<int:outfit_id>/delete')
@login_required
def delete(outfit_id):
    validate_csrf(); db=get_db(); row=db.execute('SELECT id FROM outfits WHERE id=? AND user_id=?',(outfit_id,session['user_id'])).fetchone()
    if not row: abort(404)
    db.execute('DELETE FROM outfits WHERE id=? AND user_id=?',(outfit_id,session['user_id'])); db.commit(); flash('Outfit deleted.','success')
    return redirect(url_for('outfits.index'))
