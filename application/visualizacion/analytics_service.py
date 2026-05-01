import json
from datetime import date

from infrastructure.repositories.post_repository import PostRepository
from infrastructure.repositories.redis_cache_repository import RedisCacheRepository


class AnalyticsService:
    def __init__(
        self,
        post_repository: PostRepository | None = None,
        cache_repository: RedisCacheRepository | None = None,
    ) -> None:
        self.post_repository = post_repository or PostRepository()
        self.cache_repository = cache_repository or RedisCacheRepository()

    def sentiment_distribution(self) -> dict:
        return self.post_repository.sentiment_distribution()

    def engagement_summary(self) -> dict:
        return self.post_repository.engagement_summary()

    def sentiment_timeline(self, platform: str, date_from: date, date_to: date) -> list[dict]:
        return self._cached_timeline(
            f"cache:timeline:sentiment:{platform}:{date_from.isoformat()}:{date_to.isoformat()}",
            lambda: self.post_repository.sentiment_timeline(platform, date_from, date_to),
        )

    def engagement_timeline(self, platform: str, date_from: date, date_to: date) -> list[dict]:
        return self._cached_timeline(
            f"cache:timeline:engagement:{platform}:{date_from.isoformat()}:{date_to.isoformat()}",
            lambda: self.post_repository.engagement_timeline(platform, date_from, date_to),
        )

    def _cached_timeline(self, key: str, loader) -> list[dict]:
        cached = self.cache_repository.client.get(key)
        if cached:
            return json.loads(cached)
        data = loader()
        self.cache_repository.client.setex(key, 300, json.dumps(data))
        return data
