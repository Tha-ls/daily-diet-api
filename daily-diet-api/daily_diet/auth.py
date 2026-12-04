import re
from flask import Blueprint, jsonify, request, session
from flask_login import login_user, logout_user, login_required, current_user
from sqlalchemy.exc import IntegrityError
from .extensions import db
from .models import User

auth_bp = Blueprint('auth', __name__, url_prefix='/auth')


def valid_email(email):
    return (isinstance(email, str) and len(email) <= 254
            and re.fullmatch(r'[^\s@]+@[^\s@]+\.[^\s@]+', email) is not None)


@auth_bp.post('/register')
def register():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify(message='Envie um objeto JSON válido.'), 400

    name = data.get('name')
    email = data.get('email')
    password = data.get('password')
    if not isinstance(name, str) or not 1 <= len(name.strip()) <= 120:
        return jsonify(message='Informe um nome válido (até 120 caracteres).'), 400
    if not valid_email(email):
        return jsonify(message='Informe um e-mail válido.'), 400
    if not isinstance(password, str) or not 8 <= len(password) <= 128:
        return jsonify(message='A senha deve ter entre 8 e 128 caracteres.'), 400

    email = email.lower()
    user = User(name=name.strip(), email=email)
    user.set_password(password)
    db.session.add(user)
    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return jsonify(message='E-mail já cadastrado.'), 409
    return jsonify(user.to_dict()), 201


@auth_bp.post('/login')
def login():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify(message='Envie um objeto JSON válido.'), 400
    email = data.get('email')
    password = data.get('password')
    if not valid_email(email) or not isinstance(password, str) or len(password) > 128:
        return jsonify(message='E-mail ou senha inválidos.'), 401

    user = db.session.scalar(db.select(User).where(User.email == email.lower()))
    if user is None or not user.check_password(password):
        return jsonify(message='E-mail ou senha inválidos.'), 401
    session.clear()
    login_user(user)
    return jsonify(message='Login realizado com sucesso.', user=user.to_dict()), 200


@auth_bp.post('/logout')
@login_required
def logout():
    logout_user()
    session.clear()
    return jsonify(message='Logout realizado com sucesso.'), 200


@auth_bp.get('/me')
@login_required
def me():
    return jsonify(current_user.to_dict()), 200
