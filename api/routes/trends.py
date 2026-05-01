from flask import Blueprint, jsonify, request

from api.routes.request_utils import parse_limit
from api.routes.serialization import serialize
from application.visualizacion.dashboard_service import DashboardService

trends_bp = Blueprint("trends", __name__, url_prefix="/api/trends")


@trends_bp.get("")
def list_trends():
    limit = parse_limit(default=20, maximum=100)
    service = DashboardService()
    return jsonify(serialize({"data": service.recent_trends(limit=limit)}))


@trends_bp.get("/hashtags")
def top_hashtags():
    platform = request.args.get("platform")
    limit = parse_limit(default=10, maximum=100)
    service = DashboardService()
    return jsonify(serialize({"data": service.top_hashtags(platform=platform, limit=limit)}))
