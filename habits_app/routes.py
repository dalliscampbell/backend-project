from flask import Blueprint, g, jsonify, request

from .decorators import login_required
from .errors import error
from .extensions import db
from .models import Habit

main_bp = Blueprint("main", __name__)


@main_bp.get("/health")
def health():
    return {"status": "ok"}


@main_bp.post("/habits")
@login_required
def create_habit():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return error(400, "validation_error", "Request body must be a JSON object.")

    if set(data) - {"name"}:
        return error(400, "validation_error", "Only name can be provided.")

    name = data.get("name")
    if not isinstance(name, str):
        return error(400, "validation_error", "Name is required.")
    name = name.strip()
    if not (1 <= len(name) <= 100):
        return error(400, "validation_error", "Name must be 1 to 100 characters.")

    habit = Habit(name=name, user_id=g.current_user.id)
    db.session.add(habit)
    db.session.commit()

    return jsonify(
        {
            "id": habit.id,
            "name": habit.name,
            "created_at": habit.created_at.isoformat(),
        }
    ), 201


def parse_positive_int(name, default, maximum=None):
    """Read a positive integer query parameter.

    Returns (value, None) on success or (None, error_response) on bad input.
    """
    raw = request.args.get(name)
    if raw is None:
        return default, None
    try:
        value = int(raw)
    except ValueError:
        return None, error(400, "validation_error", f"{name} must be a positive integer.")
    if value < 1:
        return None, error(400, "validation_error", f"{name} must be a positive integer.")
    if maximum is not None and value > maximum:
        return None, error(400, "validation_error", f"{name} must be at most {maximum}.")
    return value, None


@main_bp.get("/habits")
@login_required
def list_habits():
    page, err = parse_positive_int("page", 1)
    if err:
        return err
    per_page, err = parse_positive_int("per_page", 10, maximum=50)
    if err:
        return err

    query = Habit.query.filter_by(user_id=g.current_user.id)
    total = query.count()
    habits = (
        query.order_by(Habit.created_at.desc(), Habit.id.desc())
        .limit(per_page)
        .offset((page - 1) * per_page)
        .all()
    )
    return jsonify(
        {
            "items": [
                {
                    "id": h.id,
                    "name": h.name,
                    "created_at": h.created_at.isoformat(),
                }
                for h in habits
            ],
            "page": page,
            "per_page": per_page,
            "total": total,
            "pages": -(-total // per_page),
        }
    ), 200


def get_owned_habit(habit_id):
    """Return the current user's habit with this id, or None.

    Ownership is enforced here and only here: a habit that belongs to someone
    else looks exactly like a habit that does not exist.
    """
    return Habit.query.filter_by(id=habit_id, user_id=g.current_user.id).first()


@main_bp.get("/habits/<int:habit_id>")
@login_required
def get_habit(habit_id):
    habit = get_owned_habit(habit_id)
    if habit is None:
        return error(404, "not_found", "Habit not found.")
    return jsonify(
        {
            "id": habit.id,
            "name": habit.name,
            "created_at": habit.created_at.isoformat(),
        }
    ), 200


@main_bp.patch("/habits/<int:habit_id>")
@login_required
def update_habit(habit_id):
    habit = get_owned_habit(habit_id)
    if habit is None:
        return error(404, "not_found", "Habit not found.")

    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return error(400, "validation_error", "Request body must be a JSON object.")
    if set(data) - {"name"}:
        return error(400, "validation_error", "Only name can be provided.")

    name = data.get("name")
    if not isinstance(name, str):
        return error(400, "validation_error", "Name is required.")
    name = name.strip()
    if not (1 <= len(name) <= 100):
        return error(400, "validation_error", "Name must be 1 to 100 characters.")

    habit.name = name
    db.session.commit()
    return jsonify(
        {
            "id": habit.id,
            "name": habit.name,
            "created_at": habit.created_at.isoformat(),
        }
    ), 200


@main_bp.delete("/habits/<int:habit_id>")
@login_required
def delete_habit(habit_id):
    habit = get_owned_habit(habit_id)
    if habit is None:
        return error(404, "not_found", "Habit not found.")

    db.session.delete(habit)
    db.session.commit()
    return "", 204
