from flask import Blueprint, jsonify

from infrastructure.redis.connection import get_redis_client

health_bp = Blueprint("health", __name__, url_prefix="/api")


@health_bp.get("/health")
def health():
    status = {"api": "ok", "redis": "unknown", "cassandra": "unknown"}
    try:
        status["redis"] = "ok" if get_redis_client().ping() else "error"
    except Exception as exc:
        status["redis"] = f"error: {exc}"

    try:
        from infrastructure.cassandra.connection import get_cassandra_session

        get_cassandra_session().execute("SELECT release_version FROM system.local")
        status["cassandra"] = "ok"
    except Exception as exc:
        status["cassandra"] = f"error: {exc}"
    return jsonify(status)
