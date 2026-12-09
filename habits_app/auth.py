from flask import Blueprint, jsonify, request
from sqlalchemy.exc import IntegrityError
from werkzeug.security import generate_password_hash

from .extensions import db
from .models import User

auth_bp = Blueprint("auth", __name__)

EMAIL_MAX = 255
PASSWORD_MIN = 8
PASSWORD_MAX = 128


def error(status, code, message):
    return jsonify({"code": code, "message": message}), status


def is_valid_email(email):
    if not email or len(email) > EMAIL_MAX or " " in email:
        return False
    local, at, domain = email.partition("@")
    return bool(at and local and domain and "@" not in domain)


@auth_bp.post("/register")
def register():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return error(400, "validation_error", "Request body must be a JSON object.")

    email = data.get("email")
    password = data.get("password")

    if not isinstance(email, str):
        return error(400, "validation_error", "A valid email is required.")
    email = email.strip().lower()
    if not is_valid_email(email):
        return error(400, "validation_error", "A valid email is required.")

    if not isinstance(password, str) or not (PASSWORD_MIN <= len(password) <= PASSWORD_MAX):
        return error(
            400,
            "validation_error",
            f"Password must be {PASSWORD_MIN} to {PASSWORD_MAX} characters.",
        )

    if User.query.filter_by(email=email).first():
        return error(409, "email_taken", "That email is already registered.")

    user = User(email=email, password_hash=generate_password_hash(password))
    db.session.add(user)
    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return error(409, "email_taken", "That email is already registered.")

    return jsonify({"id": user.id, "email": user.email}), 201
