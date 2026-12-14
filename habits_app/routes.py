from flask import Blueprint, g, jsonify, request

from .auth import error, login_required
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


@main_bp.get("/habits")
@login_required
def list_habits():
    habits = (
        Habit.query.filter_by(user_id=g.current_user.id)
        .order_by(Habit.created_at.desc(), Habit.id.desc())
        .all()
    )
    return jsonify(
        [
            {
                "id": h.id,
                "name": h.name,
                "created_at": h.created_at.isoformat(),
            }
            for h in habits
        ]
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
