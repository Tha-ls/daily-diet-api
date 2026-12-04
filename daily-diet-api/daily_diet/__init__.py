import os
import secrets

from flask import Flask, jsonify
from werkzeug.exceptions import HTTPException
from .extensions import db, login_manager


def create_app(test_config=None):
    app = Flask(__name__, instance_relative_config=True)
    app.config.from_mapping(
        SECRET_KEY=os.environ.get('SECRET_KEY') or secrets.token_hex(32),
        SQLALCHEMY_DATABASE_URI='sqlite:///daily_diet.db',
        SQLALCHEMY_TRACK_MODIFICATIONS=False,
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE='Lax',
        MAX_CONTENT_LENGTH=64 * 1024,
    )
    if test_config is not None:
        app.config.update(test_config)

    os.makedirs(app.instance_path, exist_ok=True)
    db.init_app(app)
    login_manager.init_app(app)

    from .models import User
    from .auth import auth_bp
    from .meals import meals_bp

    @login_manager.user_loader
    def load_user(user_id):
        try:
            return db.session.get(User, int(user_id))
        except (TypeError, ValueError):
            return None

    @login_manager.unauthorized_handler
    def unauthorized():
        return jsonify(message='Faça login para acessar este recurso.'), 401

    @app.errorhandler(HTTPException)
    def handle_http_error(error):
        return jsonify(message=error.description), error.code

    @app.get('/')
    def home():
        return jsonify(name='Daily Diet API', status='online',
                       endpoints={'register': '/auth/register', 'login': '/auth/login',
                                  'logout': '/auth/logout', 'meals': '/meals'})

    app.register_blueprint(auth_bp)
    app.register_blueprint(meals_bp)

    with app.app_context():
        db.create_all()

    return app
