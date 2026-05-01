from flask import Blueprint, jsonify, request

from api.routes.request_utils import parse_datetime_range, parse_limit
from api.routes.serialization import serialize
from application.visualizacion.dashboard_service import DashboardService
from infrastructure.repositories.post_repository import PostRepository

posts_bp = Blueprint("posts", __name__, url_prefix="/api/posts")


@posts_bp.get("")
def list_posts():
    platform = request.args.get("platform")
    limit = parse_limit(default=50, maximum=500)
    service = DashboardService()
    posts = service.recent_posts(platform=platform, limit=limit)
    return jsonify(serialize({"data": posts, "total": len(posts), "has_more": len(posts) == limit}))


@posts_bp.get("/by-sentiment")
def list_posts_by_sentiment():
    sentiment = request.args.get("sentiment", "").lower()
    platform = request.args.get("platform", "").lower()
    if sentiment not in {"positive", "negative", "neutral"}:
        return jsonify({"error": "sentiment must be positive, negative or neutral"}), 400
    if platform not in {"twitter", "reddit"}:
        return jsonify({"error": "platform must be twitter or reddit"}), 400
    try:
        date_from, date_to = parse_datetime_range()
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400
    limit = parse_limit(default=50, maximum=500)
    posts = PostRepository().list_by_sentiment_date(sentiment, platform, date_from, date_to, limit)
    return jsonify(serialize({"data": posts, "total": len(posts), "has_more": len(posts) == limit}))


@posts_bp.get("/<post_id>")
def get_post(post_id: str):
    post = PostRepository().get_by_id(post_id)
    if not post:
        return jsonify({"error": "post_not_found"}), 404
    return jsonify(serialize(post))
