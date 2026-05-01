from flask import Blueprint, jsonify

from api.routes.serialization import serialize
from infrastructure.repositories.user_repository import UserRepository

users_bp = Blueprint("users", __name__, url_prefix="/api/users")


@users_bp.get("/<user_id>")
def get_user(user_id: str):
    user = UserRepository().get_by_id(user_id)
    if not user:
        return jsonify({"error": "user_not_found"}), 404
    return jsonify(serialize(user))
