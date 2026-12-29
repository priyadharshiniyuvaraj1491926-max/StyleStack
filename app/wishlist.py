import csv
from io import StringIO
from flask import Blueprint, render_template, request, redirect, url_for, flash, session, abort, Response
from .db import get_db
from .security import login_required, validate_csrf
wishlist_bp=Blueprint('wishlist',__name__,url_prefix='/wishlist')
def owned_item(item_id):
    item=get_db().execute('SELECT * FROM wishlist WHERE id=? AND user_id=?',(item_id,session['user_id'])).fetchone()
    if item is None: abort(404)
    return item
def csv_safe(value):
    text='' if value is None else str(value)
    return "'"+text if text.startswith(('=','+','-','@','\t','\r')) else text
@wishlist_bp.get('/export.csv')
@login_required
def export_csv():
    rows=get_db().execute('SELECT name,notes,created_at FROM wishlist WHERE user_id=? ORDER BY created_at DESC',(session['user_id'],)).fetchall()
    output=StringIO(newline=''); writer=csv.writer(output)
    writer.writerow(['Item','Notes','Created'])
    for row in rows: writer.writerow([csv_safe(row[key]) for key in ('name','notes','created_at')])
    return Response(output.getvalue(),mimetype='text/csv',headers={'Content-Disposition':'attachment; filename=stylestack-wishlist.csv'})
@wishlist_bp.route('/',methods=['GET','POST'])
@login_required
def index():
    db=get_db()
    if request.method=='POST':
        validate_csrf(); name=request.form.get('name','').strip(); notes=request.form.get('notes','').strip()
        if not name or len(name)>100: flash('Wishlist item name is required.','error'); return redirect(url_for('wishlist.index'))
        db.execute('INSERT INTO wishlist(user_id,name,notes) VALUES(?,?,?)',(session['user_id'],name,notes[:500])); db.commit(); flash('Wishlist item added.','success'); return redirect(url_for('wishlist.index'))
    q=request.args.get('q','').strip(); sort=request.args.get('sort','newest')
    sql='SELECT * FROM wishlist WHERE user_id=?'; args=[session['user_id']]
    if q: sql+=' AND (name LIKE ? OR notes LIKE ?)'; args.extend([f'%{q}%']*2)
    ordering={'newest':'created_at DESC, id DESC','oldest':'created_at ASC, id ASC','name':'name COLLATE NOCASE ASC'}
    items=db.execute(sql+' ORDER BY '+ordering.get(sort,ordering['newest']),args).fetchall()
    return render_template('wishlist/index.html',items=items,q=q,sort=sort)
@wishlist_bp.route('/<int:item_id>/edit',methods=['GET','POST'])
@login_required
def edit(item_id):
    item=owned_item(item_id)
    if request.method=='GET': return render_template('wishlist/edit.html',item=item)
    validate_csrf(); name=request.form.get('name','').strip(); notes=request.form.get('notes','').strip()
    if not name or len(name)>100:
        flash('Wishlist item name is required.','error')
        return render_template('wishlist/edit.html',item=item),400
    db=get_db(); db.execute('UPDATE wishlist SET name=?,notes=? WHERE id=? AND user_id=?',(name,notes[:500],item_id,session['user_id']))
    db.commit(); flash('Wishlist item updated.','success'); return redirect(url_for('wishlist.index'))
@wishlist_bp.post('/bulk-delete')
@login_required
def bulk_delete():
    validate_csrf(); raw_ids=request.form.getlist('item_ids')
    if not raw_ids:
        flash('Select at least one wishlist item.','error')
        return redirect(url_for('wishlist.index'))
    try: ids=list(dict.fromkeys(int(value) for value in raw_ids))
    except ValueError: abort(400)
    db=get_db(); marks=','.join('?' for _ in ids)
    rows=db.execute(f'SELECT id FROM wishlist WHERE user_id=? AND id IN ({marks})',[session['user_id'],*ids]).fetchall()
    if len(rows)!=len(ids): abort(404)
    db.execute(f'DELETE FROM wishlist WHERE user_id=? AND id IN ({marks})',[session['user_id'],*ids])
    db.commit(); flash(f'Removed {len(rows)} wishlist item(s).','success')
    return redirect(url_for('wishlist.index'))
@wishlist_bp.post('/<int:item_id>/delete')
@login_required
def delete(item_id):
    validate_csrf(); db=get_db(); cur=db.execute('DELETE FROM wishlist WHERE id=? AND user_id=?',(item_id,session['user_id']))
    if cur.rowcount==0: abort(404)
    db.commit(); flash('Wishlist item removed.','success'); return redirect(url_for('wishlist.index'))
