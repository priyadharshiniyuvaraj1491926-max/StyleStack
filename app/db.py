import sqlite3
from flask import current_app, g
SCHEMA = '''
CREATE TABLE IF NOT EXISTS users (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL, email TEXT NOT NULL UNIQUE COLLATE NOCASE, password_hash TEXT NOT NULL, created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS clothing_items (id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE, name TEXT NOT NULL, item_type TEXT NOT NULL, category TEXT NOT NULL DEFAULT '', colour TEXT NOT NULL DEFAULT '', season TEXT NOT NULL DEFAULT '', notes TEXT NOT NULL DEFAULT '', image_filename TEXT, created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);
CREATE INDEX IF NOT EXISTS idx_clothing_user ON clothing_items(user_id);
CREATE TABLE IF NOT EXISTS outfits (id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE, name TEXT NOT NULL, notes TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS outfit_items (outfit_id INTEGER NOT NULL REFERENCES outfits(id) ON DELETE CASCADE, clothing_item_id INTEGER NOT NULL REFERENCES clothing_items(id) ON DELETE CASCADE, PRIMARY KEY(outfit_id, clothing_item_id));
CREATE TABLE IF NOT EXISTS wishlist (id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE, name TEXT NOT NULL, notes TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS login_attempts (email TEXT PRIMARY KEY COLLATE NOCASE, attempts INTEGER NOT NULL DEFAULT 0, window_started_at TEXT NOT NULL, locked_until TEXT);
'''
def get_db():
    if 'db' not in g:
        g.db = sqlite3.connect(current_app.config['DATABASE'])
        g.db.row_factory = sqlite3.Row
        g.db.execute('PRAGMA foreign_keys = ON')
    return g.db
def close_db(error=None):
    db = g.pop('db', None)
    if db is not None: db.close()
def init_db():
    get_db().executescript(SCHEMA)
    get_db().commit()
def init_app(app):
    app.teardown_appcontext(close_db)
    with app.app_context(): init_db()
