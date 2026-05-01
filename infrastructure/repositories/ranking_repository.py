from infrastructure.repositories.post_repository import PostRepository


class RankingRepository:
    def __init__(self, redis_client=None, post_repository: PostRepository | None = None) -> None:
        from infrastructure.redis.connection import get_redis_client

        self.client = redis_client or get_redis_client()
        self.post_repository = post_repository or PostRepository()

    def top_engagement(self, platform: str | None = None, limit: int = 20) -> list[dict]:
        key = f"ranking:engagement:{platform}" if platform else "ranking:engagement"
        return self._top_posts_from_zset(key, limit)

    def top_sentiment(self, sentiment_type: str = "positive", platform: str | None = None, limit: int = 20) -> list[dict]:
        if sentiment_type not in {"positive", "negative"}:
            raise ValueError("sentiment_type must be positive or negative")
        key = f"ranking:{sentiment_type}:{platform}" if platform else f"ranking:{sentiment_type}"
        return self._top_posts_from_zset(key, limit)

    def _top_posts_from_zset(self, key: str, limit: int) -> list[dict]:
        rows = self.client.zrevrange(key, 0, max(limit - 1, 0), withscores=True)
        ranked_posts: list[dict] = []
        for post_id, score in rows:
            post = self.post_repository.get_by_id(post_id)
            if not post:
                continue
            post["ranking_score"] = score
            ranked_posts.append(post)
        return ranked_posts
