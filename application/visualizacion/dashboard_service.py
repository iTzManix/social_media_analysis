from datetime import date

from infrastructure.repositories.post_repository import PostRepository
from infrastructure.repositories.redis_cache_repository import RedisCacheRepository
from infrastructure.repositories.trend_repository import TrendRepository


class DashboardService:
    def __init__(
        self,
        post_repository: PostRepository | None = None,
        trend_repository: TrendRepository | None = None,
        cache_repository: RedisCacheRepository | None = None,
    ) -> None:
        self.post_repository = post_repository or PostRepository()
        self.trend_repository = trend_repository or TrendRepository()
        self.cache_repository = cache_repository or RedisCacheRepository()

    def recent_posts(self, platform: str | None = None, limit: int = 50) -> list[dict]:
        if platform:
            return self.post_repository.list_by_platform(platform, limit)
        return self.post_repository.list_recent(limit)

    def top_hashtags(self, platform: str | None = None, limit: int = 10) -> list[dict]:
        return self.cache_repository.top_hashtags(platform=platform, limit=limit)

    def recent_trends(self, limit: int = 20) -> list[dict]:
        trends: list[dict] = []
        for platform in ("twitter", "reddit"):
            trends.extend(self.trend_repository.list_recent_by_platform(platform=platform, limit=limit))
        trends.sort(key=lambda item: item.get("bucket_end"), reverse=True)
        return trends[:limit]

    def summary(self, date_from: date | None = None, date_to: date | None = None) -> dict:
        data = {
            "platform_counts": self.cache_repository.platform_counts(),
            "top_hashtags": self.top_hashtags(limit=10),
            "recent_posts": self.recent_posts(limit=10),
        }
        if date_from and date_to:
            from application.visualizacion.analytics_service import AnalyticsService

            analytics = AnalyticsService(post_repository=self.post_repository, cache_repository=self.cache_repository)
            data["period"] = {"from": date_from.isoformat(), "to": date_to.isoformat()}
            data["sentiment_timeline"] = {
                "twitter": analytics.sentiment_timeline("twitter", date_from, date_to),
                "reddit": analytics.sentiment_timeline("reddit", date_from, date_to),
            }
            data["engagement_timeline"] = {
                "twitter": analytics.engagement_timeline("twitter", date_from, date_to),
                "reddit": analytics.engagement_timeline("reddit", date_from, date_to),
            }
        return data
