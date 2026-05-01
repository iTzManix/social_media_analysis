from datetime import datetime

from domain.entities.trend import Trend


class TrendRepository:
    def __init__(self, session=None) -> None:
        from infrastructure.cassandra.connection import get_cassandra_session

        self.session = session or get_cassandra_session()

    def save(self, trend: Trend) -> None:
        self.session.execute(
            """
            INSERT INTO trends (
              bucket_start, hashtag, trend_id, bucket_end,
              score, growth_velocity, category, platform
            ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
            """,
            (
                trend.period_start,
                trend.hashtag,
                trend.trend_id,
                trend.period_end,
                trend.score,
                trend.growth_velocity,
                trend.category,
                trend.platform,
            ),
        )
        self.session.execute(
            """
            INSERT INTO trends_by_platform (
              platform, bucket_end, trend_id, hashtag, bucket_start,
              score, growth_velocity, category
            ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
            """,
            (
                trend.platform,
                trend.period_end,
                trend.trend_id,
                trend.hashtag,
                trend.period_start,
                trend.score,
                trend.growth_velocity,
                trend.category,
            ),
        )

    def list_recent(self, bucket_start: datetime, limit: int = 20) -> list[dict]:
        rows = self.session.execute(
            "SELECT * FROM trends WHERE bucket_start = %s LIMIT %s",
            (bucket_start, min(limit, 100)),
        )
        return [dict(row._asdict()) for row in rows]

    def list_recent_by_platform(self, platform: str = "twitter", limit: int = 20) -> list[dict]:
        rows = self.session.execute(
            "SELECT * FROM trends_by_platform WHERE platform = %s LIMIT %s",
            (platform, min(limit, 100)),
        )
        return [dict(row._asdict()) for row in rows]
