from flask import Blueprint, jsonify, request

from api.routes.request_utils import parse_limit
from api.routes.serialization import serialize
from infrastructure.repositories.ranking_repository import RankingRepository

rankings_bp = Blueprint("rankings", __name__, url_prefix="/api/rankings")


@rankings_bp.get("/engagement")
def engagement_ranking():
    platform = request.args.get("platform")
    limit = parse_limit(default=20, maximum=500)
    posts = RankingRepository().top_engagement(platform=platform, limit=limit)
    return jsonify(serialize({"data": posts, "total": len(posts), "has_more": len(posts) == limit}))


@rankings_bp.get("/sentiment")
def sentiment_ranking():
    platform = request.args.get("platform")
    sentiment_type = request.args.get("type", "positive").lower()
    if sentiment_type not in {"positive", "negative"}:
        return jsonify({"error": "type must be positive or negative"}), 400
    limit = parse_limit(default=20, maximum=500)
    posts = RankingRepository().top_sentiment(sentiment_type=sentiment_type, platform=platform, limit=limit)
    return jsonify(serialize({"data": posts, "total": len(posts), "has_more": len(posts) == limit}))
