from datetime import datetime, timedelta, timezone
from functools import wraps

import jwt
from flask import Blueprint, current_app, g, jsonify, request
from sqlalchemy.exc import IntegrityError
from werkzeug.security import check_password_hash, generate_password_hash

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


@auth_bp.post("/login")
def login():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return error(400, "validation_error", "Request body must be a JSON object.")

    email = data.get("email")
    password = data.get("password")
    if not isinstance(email, str) or not email.strip():
        return error(400, "validation_error", "Email and password are required.")
    if not isinstance(password, str) or not password:
        return error(400, "validation_error", "Email and password are required.")

    user = User.query.filter_by(email=email.strip().lower()).first()
    if user is None or not check_password_hash(user.password_hash, password):
        return error(401, "invalid_credentials", "Invalid email or password")

    now = datetime.now(timezone.utc)
    payload = {
        "sub": str(user.id),
        "role": "user",
        "iat": now,
        "exp": now + timedelta(seconds=current_app.config["JWT_EXPIRES_SECONDS"]),
    }
    token = jwt.encode(
        payload, current_app.config["JWT_SECRET_KEY"], algorithm="HS256"
    )
    return jsonify({"token": token}), 200


def login_required(view):
    @wraps(view)
    def wrapper(*args, **kwargs):
        header = request.headers.get("Authorization", "")
        scheme, _, token = header.partition(" ")
        if scheme != "Bearer" or not token:
            return error(401, "unauthorized", "Missing or malformed token.")

        try:
            payload = jwt.decode(
                token,
                current_app.config["JWT_SECRET_KEY"],
                algorithms=["HS256"],
                options={"require": ["exp", "sub"]},
            )
            user_id = int(payload["sub"])
        except jwt.ExpiredSignatureError:
            return error(401, "token_expired", "Token has expired.")
        except (jwt.InvalidTokenError, ValueError):
            return error(401, "unauthorized", "Missing or malformed token.")

        user = db.session.get(User, user_id)
        if user is None:
            return error(401, "unauthorized", "Missing or malformed token.")

        g.current_user = user
        return view(*args, **kwargs)

    return wrapper


@auth_bp.get("/profile")
@login_required
def profile():
    user = g.current_user
    return jsonify(
        {
            "id": user.id,
            "email": user.email,
            "created_at": user.created_at.isoformat(),
        }
    ), 200


@auth_bp.patch("/profile")
@login_required
def update_profile():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return error(400, "validation_error", "Request body must be a JSON object.")

    if set(data) - {"email"}:
        return error(400, "validation_error", "Only email can be updated.")
    if "email" not in data:
        return error(400, "validation_error", "Provide an email to update.")

    email = data["email"]
    if not isinstance(email, str):
        return error(400, "validation_error", "A valid email is required.")
    email = email.strip().lower()
    if not is_valid_email(email):
        return error(400, "validation_error", "A valid email is required.")

    user = g.current_user
    if email != user.email:
        if User.query.filter_by(email=email).first():
            return error(409, "email_taken", "That email is already registered.")
        user.email = email
        try:
            db.session.commit()
        except IntegrityError:
            db.session.rollback()
            return error(409, "email_taken", "That email is already registered.")

    return jsonify(
        {
            "id": user.id,
            "email": user.email,
            "created_at": user.created_at.isoformat(),
        }
    ), 200


@auth_bp.get("/admin/ping")
@login_required
def admin_ping():
    if g.current_user.role != "admin":
        return error(403, "forbidden", "Admin access required.")
    return jsonify({"status": "ok", "admin": g.current_user.email}), 200
