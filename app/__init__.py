import os
from flask import Flask, redirect, url_for, session
from .db import init_app
from .auth import auth_bp
from .wardrobe import wardrobe_bp
from .outfits import outfits_bp
from .profile import profile_bp
from .wishlist import wishlist_bp

def create_app(test_config=None):
    app = Flask(__name__, instance_relative_config=True, template_folder='../templates', static_folder='../static')
    app.config.from_mapping(SECRET_KEY=os.environ.get('SECRET_KEY', 'dev-only-change-this-key'), DATABASE=os.path.join(app.instance_path, 'stylesstack.sqlite3'), UPLOAD_FOLDER=os.path.join(app.instance_path, 'uploads'), MAX_CONTENT_LENGTH=5 * 1024 * 1024, ALLOWED_IMAGE_EXTENSIONS={'png','jpg','jpeg','webp'})
    if test_config: app.config.update(test_config)
    os.makedirs(app.instance_path, exist_ok=True)
    os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
    init_app(app)
    app.register_blueprint(auth_bp)
    app.register_blueprint(wardrobe_bp)
    app.register_blueprint(outfits_bp)
    app.register_blueprint(profile_bp)
    app.register_blueprint(wishlist_bp)
    @app.get('/')
    def index(): return redirect(url_for('wardrobe.index') if session.get('user_id') else url_for('auth.register'))
    @app.get('/health')
    def health(): return {'status':'ok','application':'StyleStack'}
    return app
