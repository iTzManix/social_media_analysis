from datetime import datetime
from uuid import UUID

from domain.aggregates.social_event import SocialEvent
from domain.entities.post import Post
from domain.entities.user import User


def social_event_from_payload(payload: dict) -> SocialEvent:
    post_data = payload["post"]
    user_data = payload["user"]
    post = Post(
        post_id=UUID(post_data["post_id"]),
        user_id=UUID(post_data["user_id"]),
        content=post_data.get("content", ""),
        created_at=datetime.fromisoformat(post_data["created_at"]),
        platform=post_data.get("platform", "unknown"),
        hashtags=post_data.get("hashtags") or [],
        likes_count=int(post_data.get("likes_count") or 0),
        comments_count=int(post_data.get("comments_count") or 0),
        shares_count=int(post_data.get("shares_count") or 0),
        source_url=post_data.get("source_url") or "",
        raw_source=post_data.get("raw_source") or "",
        sentiment_label=post_data.get("sentiment_label"),
        sentiment_compound=post_data.get("sentiment_compound"),
        sentiment_negative=post_data.get("sentiment_negative"),
        sentiment_neutral=post_data.get("sentiment_neutral"),
        sentiment_positive=post_data.get("sentiment_positive"),
    )
    registered_at = user_data.get("registered_at")
    user = User(
        user_id=UUID(user_data["user_id"]),
        username=user_data.get("username") or "unknown",
        display_name=user_data.get("display_name") or "",
        bio=user_data.get("bio") or "",
        avatar_url=user_data.get("avatar_url") or "",
        followers_count=int(user_data.get("followers_count") or 0),
        verified=bool(user_data.get("verified") or False),
        region=user_data.get("region") or "",
        registered_at=datetime.fromisoformat(registered_at) if registered_at else None,
        platform=user_data.get("platform") or "",
    )
    return SocialEvent(post=post, user=user)
