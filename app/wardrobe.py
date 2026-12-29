import os, uuid, csv, shutil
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
def valid_image_content(upload, extension):
    header=upload.stream.read(12)
    upload.stream.seek(0)
    if extension in ('jpg','jpeg'):
        return header.startswith(b'\xff\xd8\xff')
    if extension=='png':
        return header.startswith(b'\x89PNG\r\n\x1a\n')
    if extension=='webp':
        return len(header)>=12 and header[:4]==b'RIFF' and header[8:12]==b'WEBP'
    return False
@wardrobe_bp.get('/')
@login_required
def index():
    db=get_db(); q=request.args.get('q','').strip()
    filters={key:request.args.get(key,'').strip() for key in ('category','item_type','colour','season')}
    sql='SELECT * FROM clothing_items WHERE user_id=?'; args=[session['user_id']]
    if q:
        sql+=' AND (name LIKE ? OR colour LIKE ? OR item_type LIKE ? OR notes LIKE ?)'
        args.extend([f'%{q}%']*4)
    for column,value in filters.items():
        if value:
            sql+=f' AND {column}=?'; args.append(value)
    sort=request.args.get('sort','newest')
    ordering={'newest':'created_at DESC, id DESC','oldest':'created_at ASC, id ASC','name':'name COLLATE NOCASE ASC','name_desc':'name COLLATE NOCASE DESC'}
    sql+=' ORDER BY '+ordering.get(sort,ordering['newest'])
    items=db.execute(sql,args).fetchall()
    options={}
    for column in ('category','item_type','colour','season'):
        options[column]=db.execute(f"SELECT DISTINCT {column} AS value FROM clothing_items WHERE user_id=? AND {column}<>'' ORDER BY {column} COLLATE NOCASE",(session['user_id'],)).fetchall()
    return render_template('wardrobe/index.html',items=items,q=q,filters=filters,options=options,sort=sort)
@wardrobe_bp.get('/<int:item_id>')
@login_required
def detail(item_id):
    item=owned_item(item_id)
    return render_template('wardrobe/detail.html',item=item)
@wardrobe_bp.get('/summary')
@login_required
def summary():
    db=get_db(); user_id=session['user_id']
    total=db.execute('SELECT COUNT(*) AS total FROM clothing_items WHERE user_id=?',(user_id,)).fetchone()['total']
    categories=db.execute("SELECT category,COUNT(*) AS count FROM clothing_items WHERE user_id=? AND category<>'' GROUP BY category ORDER BY count DESC,category",(user_id,)).fetchall()
    seasons=db.execute("SELECT season,COUNT(*) AS count FROM clothing_items WHERE user_id=? AND season<>'' GROUP BY season ORDER BY count DESC,season",(user_id,)).fetchall()
    colours=db.execute("SELECT colour,COUNT(*) AS count FROM clothing_items WHERE user_id=? AND colour<>'' GROUP BY colour ORDER BY count DESC,colour LIMIT 8",(user_id,)).fetchall()
    return render_template('wardrobe/summary.html',total=total,categories=categories,seasons=seasons,colours=colours)
def csv_safe(value):
    text='' if value is None else str(value)
    return "'"+text if text.startswith(('=','+','-','@','\t','\r')) else text
@wardrobe_bp.get('/export.csv')
@login_required
def export_csv():
    rows=get_db().execute('SELECT name,item_type,category,colour,season,notes,created_at FROM clothing_items WHERE user_id=? ORDER BY created_at DESC',(session['user_id'],)).fetchall()
    output=StringIO(newline='')
    writer=csv.writer(output)
    writer.writerow(['Name','Type','Category','Colour','Season','Notes','Created'])
    for row in rows:
        writer.writerow([csv_safe(row[key]) for key in ('name','item_type','category','colour','season','notes','created_at')])
    from flask import Response
    return Response(output.getvalue(),mimetype='text/csv',headers={'Content-Disposition':'attachment; filename=stylestack-wardrobe.csv'})
@wardrobe_bp.post('/bulk-delete')
@login_required
def bulk_delete():
    validate_csrf(); raw_ids=request.form.getlist('item_ids')
    if not raw_ids:
        flash('Select at least one clothing item.','error')
        return redirect(url_for('wardrobe.index'))
    try: ids=list(dict.fromkeys(int(value) for value in raw_ids))
    except ValueError: abort(400)
    db=get_db(); marks=','.join('?' for _ in ids)
    rows=db.execute(f'SELECT id,image_filename FROM clothing_items WHERE user_id=? AND id IN ({marks})',[session['user_id'],*ids]).fetchall()
    if len(rows)!=len(ids): abort(404)
    db.execute(f'DELETE FROM clothing_items WHERE user_id=? AND id IN ({marks})',[session['user_id'],*ids]); db.commit()
    for row in rows:
        if row['image_filename']:
            try: os.remove(os.path.join(current_app.config['UPLOAD_FOLDER'],row['image_filename']))
            except FileNotFoundError: pass
    flash(f'Deleted {len(rows)} clothing item(s).','success')
    return redirect(url_for('wardrobe.index'))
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
@wardrobe_bp.post('/<int:item_id>/replace-image')
@login_required
def replace_image(item_id):
    validate_csrf(); item=owned_item(item_id); upload=request.files.get('image')
    if upload is None or not upload.filename:
        flash('Choose a photo to upload.','error')
        return redirect(url_for('wardrobe.index'))
    safe=secure_filename(upload.filename); ext=safe.rsplit('.',1)[-1].lower() if '.' in safe else ''
    if ext not in current_app.config['ALLOWED_IMAGE_EXTENSIONS'] or not valid_image_content(upload,ext):
        flash('The uploaded file must be a valid PNG, JPG, JPEG or WEBP image.','error')
        return redirect(url_for('wardrobe.index'))
    filename=uuid.uuid4().hex+'.'+ext
    upload.save(os.path.join(current_app.config['UPLOAD_FOLDER'],filename))
    db=get_db(); db.execute('UPDATE clothing_items SET image_filename=? WHERE id=? AND user_id=?',(filename,item_id,session['user_id'])); db.commit()
    if item['image_filename']:
        try: os.remove(os.path.join(current_app.config['UPLOAD_FOLDER'],item['image_filename']))
        except FileNotFoundError: pass
    flash('Clothing photo replaced.','success')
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
        if ext not in current_app.config['ALLOWED_IMAGE_EXTENSIONS'] or not valid_image_content(image,ext):
            flash('The uploaded file must be a valid PNG, JPG, JPEG or WEBP image.','error')
            return render_template('wardrobe/form.html'),400
        filename=uuid.uuid4().hex+'.'+ext
        image.save(os.path.join(current_app.config['UPLOAD_FOLDER'],filename))
    db=get_db(); db.execute('INSERT INTO clothing_items(user_id,name,item_type,category,colour,season,notes,image_filename) VALUES(?,?,?,?,?,?,?,?)',(session['user_id'],name,item_type,request.form.get('category','').strip()[:60],request.form.get('colour','').strip()[:40],request.form.get('season','').strip()[:40],request.form.get('notes','').strip()[:500],filename)); db.commit()
    flash('Clothing item added.','success'); return redirect(url_for('wardrobe.index'))
@wardrobe_bp.route('/<int:item_id>/edit',methods=['GET','POST'])
@login_required
def edit(item_id):
    item=owned_item(item_id)
    if request.method=='GET': return render_template('wardrobe/edit.html',item=item)
    validate_csrf()
    name=request.form.get('name','').strip(); item_type=request.form.get('item_type','').strip()
    if not name or len(name)>100 or not item_type or len(item_type)>50:
        flash('Name and item type are required.','error')
        return render_template('wardrobe/edit.html',item=item),400
    db=get_db()
    db.execute('UPDATE clothing_items SET name=?,item_type=?,category=?,colour=?,season=?,notes=? WHERE id=? AND user_id=?',
        (name,item_type,request.form.get('category','').strip()[:60],request.form.get('colour','').strip()[:40],request.form.get('season','').strip()[:40],request.form.get('notes','').strip()[:500],item_id,session['user_id']))
    db.commit(); flash('Clothing item updated.','success')
    return redirect(url_for('wardrobe.index'))
@wardrobe_bp.get('/image/<filename>')
@login_required
def image(filename):
    row=get_db().execute('SELECT id FROM clothing_items WHERE user_id=? AND image_filename=?',(session['user_id'],filename)).fetchone()
    if not row: abort(404)
    return send_from_directory(current_app.config['UPLOAD_FOLDER'],filename)
@wardrobe_bp.post('/<int:item_id>/remove-image')
@login_required
def remove_image(item_id):
    validate_csrf(); item=owned_item(item_id)
    if not item['image_filename']:
        flash('This item has no photo to remove.','error')
        return redirect(url_for('wardrobe.index'))
    db=get_db()
    db.execute('UPDATE clothing_items SET image_filename=NULL WHERE id=? AND user_id=?',(item_id,session['user_id']))
    db.commit()
    try: os.remove(os.path.join(current_app.config['UPLOAD_FOLDER'],item['image_filename']))
    except FileNotFoundError: pass
    flash('Clothing photo removed.','success')
    return redirect(url_for('wardrobe.index'))
@wardrobe_bp.post('/<int:item_id>/duplicate')
@login_required
def duplicate(item_id):
    validate_csrf(); item=owned_item(item_id); db=get_db(); new_image=None
    if item['image_filename']:
        source=os.path.join(current_app.config['UPLOAD_FOLDER'],item['image_filename'])
        if os.path.isfile(source):
            extension=item['image_filename'].rsplit('.',1)[-1].lower()
            new_image=uuid.uuid4().hex+'.'+extension
            shutil.copyfile(source,os.path.join(current_app.config['UPLOAD_FOLDER'],new_image))
    db.execute('INSERT INTO clothing_items(user_id,name,item_type,category,colour,season,notes,image_filename) VALUES(?,?,?,?,?,?,?,?)',
        (session['user_id'],item['name'][:91]+' (copy)',item['item_type'],item['category'],item['colour'],item['season'],item['notes'],new_image))
    db.commit(); flash('Clothing item duplicated.','success')
    return redirect(url_for('wardrobe.index'))
@wardrobe_bp.post('/<int:item_id>/delete')
@login_required
def delete(item_id):
    validate_csrf(); item=owned_item(item_id); db=get_db(); db.execute('DELETE FROM clothing_items WHERE id=? AND user_id=?',(item_id,session['user_id'])); db.commit()
    if item['image_filename']:
        try: os.remove(os.path.join(current_app.config['UPLOAD_FOLDER'],item['image_filename']))
        except FileNotFoundError: pass
    flash('Item deleted.','success'); return redirect(url_for('wardrobe.index'))
