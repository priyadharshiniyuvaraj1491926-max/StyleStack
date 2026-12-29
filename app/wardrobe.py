import os, uuid, csv
from io import StringIO
from flask import Blueprint, render_template, request, redirect, url_for, flash, current_app, abort, send_from_directory, session
from werkzeug.utils import secure_filename
from .db import get_db
from .security import login_required, validate_csrf
wardrobe_bp=Blueprint('wardrobe',__name__,url_prefix='/wardrobe')
def owned_item(item_id):
    item=get_db().execute('SELECT * FROM clothing_items WHERE id=? AND user_id=?',(item_id,session['user_id'])).fetchone()
    if item is None: abort(404)
    return item
@wardrobe_bp.get('/')
@login_required
def index():
    db=get_db(); q=request.args.get('q','').strip(); category=request.args.get('category','').strip(); sql='SELECT * FROM clothing_items WHERE user_id=?'; args=[session['user_id']]
    if q: sql+=' AND (name LIKE ? OR colour LIKE ? OR item_type LIKE ?)'; args.extend([f'%{q}%']*3)
    if category: sql+=' AND category=?'; args.append(category)
    items=db.execute(sql+' ORDER BY created_at DESC',args).fetchall()
    categories=db.execute("SELECT DISTINCT category FROM clothing_items WHERE user_id=? AND category<>'' ORDER BY category",(session['user_id'],)).fetchall()
    return render_template('wardrobe/index.html',items=items,categories=categories,q=q,selected_category=category)
@wardrobe_bp.post('/import.csv')
@login_required
def import_csv():
    validate_csrf(); upload=request.files.get('file')
    if upload is None or not upload.filename.lower().endswith('.csv'):
        flash('Choose a CSV file to import.','error')
        return redirect(url_for('wardrobe.index'))
    try:
        raw=upload.stream.read(512001)
        if len(raw)>512000: raise ValueError('The CSV file is too large.')
        text=raw.decode('utf-8-sig')
        reader=csv.DictReader(StringIO(text))
        required={'name','item_type'}
        if not reader.fieldnames or not required.issubset(set(reader.fieldnames)):
            raise ValueError('CSV must include name and item_type columns.')
        rows=[]
        for row in reader:
            name=(row.get('name') or '').strip(); item_type=(row.get('item_type') or '').strip()
            if not name and not item_type: continue
            if not name or len(name)>100 or not item_type or len(item_type)>50:
                raise ValueError('Each row needs a valid name and item_type.')
            rows.append((session['user_id'],name,item_type,(row.get('category') or '').strip()[:60],(row.get('colour') or '').strip()[:40],(row.get('season') or '').strip()[:40],(row.get('notes') or '').strip()[:500]))
            if len(rows)>100: raise ValueError('Import is limited to 100 clothing items per file.')
        if not rows: raise ValueError('The CSV contains no clothing rows to import.')
    except (UnicodeDecodeError,csv.Error,ValueError) as error:
        flash(str(error) or 'The CSV file could not be read.','error')
        return redirect(url_for('wardrobe.index'))
    db=get_db()
    db.executemany('INSERT INTO clothing_items(user_id,name,item_type,category,colour,season,notes) VALUES(?,?,?,?,?,?,?)',rows)
    db.commit(); flash(f'Imported {len(rows)} clothing item(s).','success')
    return redirect(url_for('wardrobe.index'))
@wardrobe_bp.route('/new',methods=['GET','POST'])
@login_required
def new():
    if request.method=='GET': return render_template('wardrobe/form.html')
    validate_csrf(); name=request.form.get('name','').strip(); item_type=request.form.get('item_type','').strip()
    if not name or len(name)>100 or not item_type or len(item_type)>50:
        flash('Name and item type are required.','error'); return render_template('wardrobe/form.html'),400
    image=request.files.get('image'); filename=None
    if image and image.filename:
        safe=secure_filename(image.filename); ext=safe.rsplit('.',1)[-1].lower() if '.' in safe else ''
        if ext not in current_app.config['ALLOWED_IMAGE_EXTENSIONS']:
            flash('Use a PNG, JPG, JPEG or WEBP image.','error'); return render_template('wardrobe/form.html'),400
        filename=uuid.uuid4().hex+'.'+ext; image.save(os.path.join(current_app.config['UPLOAD_FOLDER'],filename))
    db=get_db(); db.execute('INSERT INTO clothing_items(user_id,name,item_type,category,colour,season,notes,image_filename) VALUES(?,?,?,?,?,?,?,?)',(session['user_id'],name,item_type,request.form.get('category','').strip()[:60],request.form.get('colour','').strip()[:40],request.form.get('season','').strip()[:40],request.form.get('notes','').strip()[:500],filename)); db.commit()
    flash('Clothing item added.','success'); return redirect(url_for('wardrobe.index'))
@wardrobe_bp.get('/image/<filename>')
@login_required
def image(filename):
    row=get_db().execute('SELECT id FROM clothing_items WHERE user_id=? AND image_filename=?',(session['user_id'],filename)).fetchone()
    if not row: abort(404)
    return send_from_directory(current_app.config['UPLOAD_FOLDER'],filename)
@wardrobe_bp.post('/<int:item_id>/delete')
@login_required
def delete(item_id):
    validate_csrf(); item=owned_item(item_id); db=get_db(); db.execute('DELETE FROM clothing_items WHERE id=? AND user_id=?',(item_id,session['user_id'])); db.commit()
    if item['image_filename']:
        try: os.remove(os.path.join(current_app.config['UPLOAD_FOLDER'],item['image_filename']))
        except FileNotFoundError: pass
    flash('Item deleted.','success'); return redirect(url_for('wardrobe.index'))
