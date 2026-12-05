import os
from pathlib import Path
from flask import Flask, redirect, send_from_directory, url_for
from flask_sqlalchemy import SQLAlchemy
from flask_jwt_extended import JWTManager
from flask_cors import CORS
from flask_migrate import Migrate
from config import config

# Initialize extensions
db = SQLAlchemy()
jwt = JWTManager()
migrate = Migrate()


def create_app(config_name=None, overrides=None):
    """Application factory pattern"""
    if config_name is None:
        config_name = os.getenv('FLASK_ENV', 'development')
    
    app = Flask(__name__)
    app.config.from_object(config[config_name])
    if overrides:
        app.config.update(overrides)
    
    # Initialize extensions
    db.init_app(app)
    jwt.init_app(app)
    migrate.init_app(app, db)
    CORS(app, origins=app.config['CORS_ORIGINS'])
    
    from app.api import api
    from app.cli import register_commands
    from app.services.separation import SeparationQueue

    Path(app.config['UPLOAD_FOLDER']).mkdir(parents=True, exist_ok=True)
    app.extensions['separation_queue'] = SeparationQueue(
        app.config['SEPARATION_ROOT'], app.config['MDX_PYTHON'],
        app.config['MDX_CPU'], app.config['MDX_TIMEOUT'],
    )
    register_commands(app)

    @app.get('/')
    def user_index():
        if (Path(app.static_folder) / 'user/index.html').is_file():
            return redirect(url_for('static', filename='user/index.html'))
        return redirect('/api/docs')

    @app.get('/static/uploads/<path:filename>')
    def uploaded_file(filename):
        return send_from_directory(app.config['UPLOAD_FOLDER'], filename)

    @app.get('/api/health')
    def health():
        return {'status': 'ok'}

    # Initialize API documentation
    api.init_app(app)
    
    # Register error handlers
    register_error_handlers(app)
    
    # JWT error handlers
    register_jwt_handlers(jwt)
    
    return app


def register_error_handlers(app):
    """Register error handlers"""
    
    @app.errorhandler(400)
    def bad_request(error):
        return {'message': 'Bad request'}, 400
    
    @app.errorhandler(401)
    def unauthorized(error):
        return {'message': 'Unauthorized'}, 401
    
    @app.errorhandler(403)
    def forbidden(error):
        return {'message': 'Forbidden'}, 403
    
    @app.errorhandler(404)
    def not_found(error):
        return {'message': 'Resource not found'}, 404
    
    @app.errorhandler(500)
    def internal_error(error):
        db.session.rollback()
        return {'message': 'Internal server error'}, 500


def register_jwt_handlers(jwt):
    """Register JWT error handlers"""
    
    @jwt.expired_token_loader
    def expired_token_callback(jwt_header, jwt_payload):
        return {'message': 'Token has expired'}, 401
    
    @jwt.invalid_token_loader
    def invalid_token_callback(error):
        return {'message': 'Invalid token'}, 401
    
    @jwt.unauthorized_loader
    def missing_token_callback(error):
        return {'message': 'Authorization token is missing'}, 401
    
    @jwt.needs_fresh_token_loader
    def needs_fresh_token_callback(jwt_header, jwt_payload):
        return {'message': 'Fresh token required'}, 401
    
    @jwt.revoked_token_loader
    def revoked_token_callback(jwt_header, jwt_payload):
        return {'message': 'Token has been revoked'}, 401


