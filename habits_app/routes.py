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
