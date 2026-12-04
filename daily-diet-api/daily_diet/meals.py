from datetime import datetime
from flask import Blueprint, jsonify, request
from flask_login import login_required, current_user
from .extensions import db
from .models import Meal

meals_bp = Blueprint('meals', __name__, url_prefix='/meals')
FIELDS = {'name', 'description', 'date_time', 'is_on_diet'}


def validate_meal(data):
    """Valida todos os campos antes de qualquer alteração no banco."""
    if not isinstance(data, dict):
        return None, 'Envie um objeto JSON válido.'
    if set(data) != FIELDS:
        return None, 'Informe exatamente name, description, date_time e is_on_diet.'

    name, description = data['name'], data['description']
    date_time, is_on_diet = data['date_time'], data['is_on_diet']
    if not isinstance(name, str) or not 1 <= len(name.strip()) <= 120:
        return None, 'O nome deve ter entre 1 e 120 caracteres.'
    if not isinstance(description, str) or not 1 <= len(description.strip()) <= 2000:
        return None, 'A descrição deve ter entre 1 e 2000 caracteres.'
    if not isinstance(date_time, str) or 'T' not in date_time or len(date_time) > 40:
        return None, 'Use data e hora no formato ISO 8601: AAAA-MM-DDTHH:MM:SS.'
    try:
        parsed = datetime.fromisoformat(date_time.replace('Z', '+00:00'))
    except ValueError:
        return None, 'Data ou hora inválida.'
    if not isinstance(is_on_diet, bool):
        return None, 'is_on_diet deve ser true ou false.'
    return {
        'name': name.strip(), 'description': description.strip(),
        'date_time': parsed.isoformat(), 'is_on_diet': is_on_diet,
    }, None


def find_meal(meal_id):
    # Filtra também pelo usuário para impedir acesso às refeições de outras contas.
    return db.session.scalar(db.select(Meal).where(
        Meal.id == meal_id, Meal.user_id == current_user.id))


@meals_bp.post('')
@login_required
def create_meal():
    values, error = validate_meal(request.get_json(silent=True))
    if error:
        return jsonify(message=error), 400
    meal = Meal(**values, user_id=current_user.id)
    db.session.add(meal)
    db.session.commit()
    return jsonify(meal.to_dict()), 201


@meals_bp.get('')
@login_required
def list_meals():
    meals = db.session.scalars(db.select(Meal).where(
        Meal.user_id == current_user.id).order_by(Meal.id.desc())).all()
    return jsonify([meal.to_dict() for meal in meals]), 200


@meals_bp.get('/<int:meal_id>')
@login_required
def get_meal(meal_id):
    meal = find_meal(meal_id)
    if meal is None:
        return jsonify(message='Refeição não encontrada.'), 404
    return jsonify(meal.to_dict()), 200


@meals_bp.put('/<int:meal_id>')
@login_required
def update_meal(meal_id):
    meal = find_meal(meal_id)
    if meal is None:
        return jsonify(message='Refeição não encontrada.'), 404
    values, error = validate_meal(request.get_json(silent=True))
    if error:
        return jsonify(message=error), 400
    for field, value in values.items():
        setattr(meal, field, value)
    db.session.commit()
    return jsonify(meal.to_dict()), 200


@meals_bp.delete('/<int:meal_id>')
@login_required
def delete_meal(meal_id):
    meal = find_meal(meal_id)
    if meal is None:
        return jsonify(message='Refeição não encontrada.'), 404
    db.session.delete(meal)
    db.session.commit()
    return '', 204
