from flask import Blueprint, jsonify, request

from api.routes.request_utils import parse_date_arg
from api.routes.serialization import serialize
from application.visualizacion.analytics_service import AnalyticsService
from application.visualizacion.dashboard_service import DashboardService

analytics_bp = Blueprint("analytics", __name__, url_prefix="/api/analytics")


@analytics_bp.get("/sentiment")
def sentiment_distribution():
    return jsonify(serialize({"data": AnalyticsService().sentiment_distribution()}))


@analytics_bp.get("/engagement")
def engagement_summary():
    return jsonify(serialize({"data": AnalyticsService().engagement_summary()}))


@analytics_bp.get("/dashboard")
def dashboard_summary():
    date_from = parse_date_arg("from")
    date_to = parse_date_arg("to")
    return jsonify(serialize({"data": DashboardService().summary(date_from=date_from, date_to=date_to)}))


@analytics_bp.get("/sentiment-timeline")
def sentiment_timeline():
    platform = request.args.get("platform", "").lower()
    date_from = parse_date_arg("from")
    date_to = parse_date_arg("to")
    if platform not in {"twitter", "reddit"}:
        return jsonify({"error": "platform must be twitter or reddit"}), 400
    if not date_from or not date_to:
        return jsonify({"error": "from and to are required in YYYY-MM-DD format"}), 400
    return jsonify(serialize({"data": AnalyticsService().sentiment_timeline(platform, date_from, date_to)}))


@analytics_bp.get("/engagement-timeline")
def engagement_timeline():
    platform = request.args.get("platform", "").lower()
    date_from = parse_date_arg("from")
    date_to = parse_date_arg("to")
    if platform not in {"twitter", "reddit"}:
        return jsonify({"error": "platform must be twitter or reddit"}), 400
    if not date_from or not date_to:
        return jsonify({"error": "from and to are required in YYYY-MM-DD format"}), 400
    return jsonify(serialize({"data": AnalyticsService().engagement_timeline(platform, date_from, date_to)}))
