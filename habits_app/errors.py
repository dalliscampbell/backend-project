from flask import jsonify


def error(status, code, message):
    return jsonify({"code": code, "message": message}), status
