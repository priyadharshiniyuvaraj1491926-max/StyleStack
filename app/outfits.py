import csv
from io import StringIO
from flask import Blueprint, render_template, request, redirect, url_for, flash, abort, session, Response
from .db import get_db
from .security import login_required, validate_csrf
outfits_bp=Blueprint('outfits',__name__,url_prefix='/outfits')
def owned_outfit(outfit_id):
    row=get_db().execute('SELECT * FROM outfits WHERE id=? AND user_id=?',(outfit_id,session['user_id'])).fetchone()
    if row is None: abort(404)
    return row
def selected_owned_ids(db, raw_ids):
    if not raw_ids: return None
    try: ids=list(dict.fromkeys(int(value) for value in raw_ids))
    except (TypeError,ValueError): abort(400)
    marks=','.join('?' for _ in ids)
    rows=db.execute(f'SELECT id FROM clothing_items WHERE user_id=? AND id IN ({marks})',[session['user_id'],*ids]).fetchall()
    if len(rows)!=len(ids): abort(403)
    return ids
@outfits_bp.get('/')
@login_required
def index():
    q=request.args.get('q','').strip(); sort=request.args.get('sort','newest')
    sql='SELECT * FROM outfits WHERE user_id=?'; args=[session['user_id']]
    if q:
        sql+=' AND (name LIKE ? OR notes LIKE ?)'; args.extend([f'%{q}%']*2)
    ordering={'newest':'created_at DESC, id DESC','oldest':'created_at ASC, id ASC','name':'name COLLATE NOCASE ASC'}
    rows=get_db().execute(sql+' ORDER BY '+ordering.get(sort,ordering['newest']),args).fetchall()
    return render_template('outfits/index.html',outfits=rows,q=q,sort=sort)
@outfits_bp.get('/<int:outfit_id>')
@login_required
def detail(outfit_id):
    db=get_db()
    outfit=db.execute('SELECT * FROM outfits WHERE id=? AND user_id=?',(outfit_id,session['user_id'])).fetchone()
    if outfit is None: abort(404)
    items=db.execute('SELECT c.* FROM clothing_items c JOIN outfit_items oi ON oi.clothing_item_id=c.id WHERE oi.outfit_id=? AND c.user_id=? ORDER BY c.name',(outfit_id,session['user_id'])).fetchall()
    return render_template('outfits/detail.html',outfit=outfit,items=items)
def csv_safe(value):
    text='' if value is None else str(value)
    return "'"+text if text.startswith(('=','+','-','@','\t','\r')) else text
@outfits_bp.get('/export.csv')
@login_required
def export_csv():
    rows=get_db().execute('SELECT o.name,o.notes,o.created_at,COALESCE(GROUP_CONCAT(c.name, ", "), "") AS pieces FROM outfits o LEFT JOIN outfit_items oi ON oi.outfit_id=o.id LEFT JOIN clothing_items c ON c.id=oi.clothing_item_id AND c.user_id=o.user_id WHERE o.user_id=? GROUP BY o.id ORDER BY o.created_at DESC',(session['user_id'],)).fetchall()
    output=StringIO(newline=''); writer=csv.writer(output)
    writer.writerow(['Outfit','Notes','Clothing pieces','Created'])
    for row in rows: writer.writerow([csv_safe(row[key]) for key in ('name','notes','pieces','created_at')])
    return Response(output.getvalue(),mimetype='text/csv',headers={'Content-Disposition':'attachment; filename=stylestack-outfits.csv'})
@outfits_bp.route('/new',methods=['GET','POST'])
@login_required
def new():
    db=get_db(); items=db.execute('SELECT * FROM clothing_items WHERE user_id=? ORDER BY name',(session['user_id'],)).fetchall()
    if request.method=='GET': return render_template('outfits/form.html',items=items)
    validate_csrf(); name=request.form.get('name','').strip(); raw_ids=request.form.getlist('item_ids')
    if not name or len(name)>100 or not raw_ids:
        flash('Enter an outfit name and choose at least one item.','error'); return render_template('outfits/form.html',items=items),400
    ids=selected_owned_ids(db,raw_ids)
    cur=db.execute('INSERT INTO outfits(user_id,name,notes) VALUES(?,?,?)',(session['user_id'],name,request.form.get('notes','').strip()[:500])); outfit_id=cur.lastrowid
    db.executemany('INSERT INTO outfit_items(outfit_id,clothing_item_id) VALUES(?,?)',[(outfit_id,i) for i in ids]); db.commit()
    flash('Outfit saved.','success'); return redirect(url_for('outfits.index'))
@outfits_bp.route('/<int:outfit_id>/edit',methods=['GET','POST'])
@login_required
def edit(outfit_id):
    outfit=owned_outfit(outfit_id); db=get_db()
    items=db.execute('SELECT * FROM clothing_items WHERE user_id=? ORDER BY name',(session['user_id'],)).fetchall()
    selected=[row['clothing_item_id'] for row in db.execute('SELECT clothing_item_id FROM outfit_items WHERE outfit_id=?',(outfit_id,)).fetchall()]
    if request.method=='GET': return render_template('outfits/edit.html',outfit=outfit,items=items,selected=selected)
    validate_csrf(); name=request.form.get('name','').strip(); raw_ids=request.form.getlist('item_ids')
    if not name or len(name)>100 or not raw_ids:
        flash('Enter an outfit name and choose at least one item.','error')
        return render_template('outfits/edit.html',outfit=outfit,items=items,selected=selected),400
    ids=selected_owned_ids(db,raw_ids)
    db.execute('UPDATE outfits SET name=?,notes=? WHERE id=? AND user_id=?',(name,request.form.get('notes','').strip()[:500],outfit_id,session['user_id']))
    db.execute('DELETE FROM outfit_items WHERE outfit_id=?',(outfit_id,))
    db.executemany('INSERT INTO outfit_items(outfit_id,clothing_item_id) VALUES(?,?)',[(outfit_id,i) for i in ids])
    db.commit(); flash('Outfit updated.','success'); return redirect(url_for('outfits.index'))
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
