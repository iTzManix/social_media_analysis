import json

from config import settings
from domain.entities.post import Post


class RedisCacheRepository:
    def __init__(self, client=None) -> None:
        from infrastructure.redis.connection import get_redis_client

        self.client = client or get_redis_client()

    def update_post_counters(self, post: Post) -> None:
        pipe = self.client.pipeline()
        pipe.hincrby("metrics:platform_posts", post.platform, 1)
        pipe.hincrby(f"metrics:sentiment:{post.platform}", post.sentiment_label or "neutral", 1)
        for hashtag in post.hashtags:
            pipe.zincrby("trends:hashtags", 1, hashtag)
            pipe.zincrby(f"trends:hashtags:{post.platform}", 1, hashtag)
        self._update_post_rankings(pipe, post)
        pipe.execute()

    def top_hashtags(self, platform: str | None = None, limit: int = 10) -> list[dict]:
        key = f"trends:hashtags:{platform}" if platform else "trends:hashtags"
        rows = self.client.zrevrange(key, 0, max(limit - 1, 0), withscores=True)
        return [{"hashtag": hashtag, "score": score} for hashtag, score in rows]

    def platform_counts(self) -> dict:
        return self.client.hgetall("metrics:platform_posts")

    def publish_ws_post(self, post: Post) -> None:
        self.client.publish(settings.redis_ws_channel, json.dumps({"event": "new_post", "post": post.to_dict()}))

    def publish_ws_metrics_update(self, post: Post) -> None:
        payload = {
            "event": "metrics_update",
            "platform": post.platform,
            "sentiment": post.sentiment_label or "neutral",
            "engagement_score": self._engagement_score(post),
        }
        self.client.publish(settings.redis_ws_channel, json.dumps(payload))

    def publish_ws_ranking_update(self, post: Post) -> None:
        payload = {
            "event": "ranking_update",
            "platform": post.platform,
            "post_id": str(post.post_id),
            "engagement_score": self._engagement_score(post),
            "sentiment_compound": post.sentiment_compound or 0.0,
        }
        self.client.publish(settings.redis_ws_channel, json.dumps(payload))

    def _update_post_rankings(self, pipe, post: Post) -> None:
        engagement_score = self._engagement_score(post)
        post_id = str(post.post_id)
        pipe.zadd("ranking:engagement", {post_id: engagement_score})
        pipe.zadd(f"ranking:engagement:{post.platform}", {post_id: engagement_score})

        compound = post.sentiment_compound or 0.0
        if compound >= 0:
            pipe.zadd("ranking:positive", {post_id: compound})
            pipe.zadd(f"ranking:positive:{post.platform}", {post_id: compound})
        else:
            pipe.zadd("ranking:negative", {post_id: abs(compound)})
            pipe.zadd(f"ranking:negative:{post.platform}", {post_id: abs(compound)})

        self._trim_rankings(pipe, post.platform)

    def _trim_rankings(self, pipe, platform: str, keep: int = 100000) -> None:
        for key in (
            "ranking:engagement",
            f"ranking:engagement:{platform}",
            "ranking:positive",
            f"ranking:positive:{platform}",
            "ranking:negative",
            f"ranking:negative:{platform}",
        ):
            pipe.zremrangebyrank(key, 0, -(keep + 1))

    def _engagement_score(self, post: Post) -> int:
        return post.likes_count + post.comments_count * 2 + post.shares_count * 3
