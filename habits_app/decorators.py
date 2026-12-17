from functools import wraps

import jwt
from flask import current_app, g, request

from .errors import error
from .extensions import db
from .models import User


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
