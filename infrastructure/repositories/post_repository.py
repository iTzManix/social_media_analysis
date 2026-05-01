from datetime import date, datetime, timedelta
from uuid import UUID

from domain.entities.post import Post


class PostRepository:
    def __init__(self, session=None) -> None:
        from infrastructure.cassandra.connection import get_cassandra_session

        self.session = session or get_cassandra_session()
        self._daily_metric_cache: dict[tuple[date, str], dict[str, float]] = {}

    def save(self, post: Post, username: str = "") -> None:
        self.session.execute(
            """
            INSERT INTO posts_by_id (
              post_id, user_id, username, content, created_at, platform, hashtags,
              likes_count, comments_count, shares_count, sentiment_label,
              sentiment_compound, sentiment_negative, sentiment_neutral,
              sentiment_positive, source_url, raw_source
            ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """,
            (
                post.post_id,
                post.user_id,
                username,
                post.content,
                post.created_at,
                post.platform,
                post.hashtags,
                post.likes_count,
                post.comments_count,
                post.shares_count,
                post.sentiment_label,
                post.sentiment_compound,
                post.sentiment_negative,
                post.sentiment_neutral,
                post.sentiment_positive,
                post.source_url,
                post.raw_source,
            ),
        )
        self.session.execute(
            """
            INSERT INTO posts_by_platform_date (
              platform, created_at, post_id, user_id, username, content, hashtags,
              likes_count, comments_count, shares_count, sentiment_label,
              sentiment_compound, source_url
            ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """,
            (
                post.platform,
                post.created_at,
                post.post_id,
                post.user_id,
                username,
                post.content,
                post.hashtags,
                post.likes_count,
                post.comments_count,
                post.shares_count,
                post.sentiment_label,
                post.sentiment_compound,
                post.source_url,
            ),
        )
        if post.sentiment_label:
            self.session.execute(
                """
                INSERT INTO posts_by_sentiment_date (
                  sentiment_label, platform, created_at, post_id, user_id, username,
                  content, hashtags, likes_count, comments_count, shares_count,
                  sentiment_compound, source_url
                ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                """,
                (
                    post.sentiment_label,
                    post.platform,
                    post.created_at,
                    post.post_id,
                    post.user_id,
                    username,
                    post.content,
                    post.hashtags,
                    post.likes_count,
                    post.comments_count,
                    post.shares_count,
                    post.sentiment_compound,
                    post.source_url,
                ),
            )
            self.session.execute(
                """
                UPDATE sentiment_metrics
                SET total_count = total_count + 1
                WHERE bucket_date = %s AND platform = %s AND sentiment_label = %s
                """,
                (post.created_at.date(), post.platform, post.sentiment_label),
            )
        self._update_daily_metrics(post)

    def get_by_id(self, post_id: str | UUID) -> dict | None:
        row = self.session.execute("SELECT * FROM posts_by_id WHERE post_id = %s", (UUID(str(post_id)),)).one()
        return dict(row._asdict()) if row else None

    def list_by_platform(self, platform: str, limit: int = 50) -> list[dict]:
        rows = self.session.execute(
            "SELECT * FROM posts_by_platform_date WHERE platform = %s LIMIT %s",
            (platform, min(limit, 500)),
        )
        return [dict(row._asdict()) for row in rows]

    def list_by_sentiment_date(
        self,
        sentiment_label: str,
        platform: str,
        date_from: datetime,
        date_to: datetime,
        limit: int = 50,
    ) -> list[dict]:
        rows = self.session.execute(
            """
            SELECT * FROM posts_by_sentiment_date
            WHERE sentiment_label = %s AND platform = %s
              AND created_at >= %s AND created_at <= %s
            LIMIT %s
            """,
            (sentiment_label, platform, date_from, date_to, min(limit, 500)),
        )
        return [dict(row._asdict()) for row in rows]

    def list_recent(self, limit: int = 50, platforms: tuple[str, ...] = ("twitter", "reddit")) -> list[dict]:
        posts: list[dict] = []
        for platform in platforms:
            posts.extend(self.list_by_platform(platform, limit))
        posts.sort(key=lambda item: item.get("created_at") or datetime.min, reverse=True)
        return posts[:limit]

    def sentiment_distribution(self, platforms: tuple[str, ...] = ("twitter", "reddit")) -> dict:
        distribution = {platform: {"positive": 0, "negative": 0, "neutral": 0} for platform in platforms}
        for platform in platforms:
            for post in self.list_by_platform(platform, 500):
                label = post.get("sentiment_label") or "neutral"
                distribution.setdefault(platform, {}).setdefault(label, 0)
                distribution[platform][label] += 1
        return distribution

    def engagement_summary(self, platforms: tuple[str, ...] = ("twitter", "reddit")) -> dict:
        summary = {}
        for platform in platforms:
            rows = self.list_by_platform(platform, 500)
            count = max(len(rows), 1)
            summary[platform] = {
                "posts": len(rows),
                "likes": sum(row.get("likes_count") or 0 for row in rows),
                "comments": sum(row.get("comments_count") or 0 for row in rows),
                "shares": sum(row.get("shares_count") or 0 for row in rows),
                "avg_engagement": round(
                    sum((row.get("likes_count") or 0) + (row.get("comments_count") or 0) + (row.get("shares_count") or 0) for row in rows)
                    / count,
                    2,
                ),
            }
        return summary

    def sentiment_timeline(self, platform: str, date_from: date, date_to: date) -> list[dict]:
        timeline: list[dict] = []
        for metric_date in self._date_range(date_from, date_to):
            metrics = self._daily_metric_map(metric_date, platform)
            timeline.append(
                {
                    "date": metric_date.isoformat(),
                    "positive": int(metrics.get("positive_count", 0)),
                    "negative": int(metrics.get("negative_count", 0)),
                    "neutral": int(metrics.get("neutral_count", 0)),
                    "total_posts": int(metrics.get("total_posts", 0)),
                    "avg_sentiment": round(metrics.get("avg_sentiment", 0.0), 4),
                }
            )
        return timeline

    def engagement_timeline(self, platform: str, date_from: date, date_to: date) -> list[dict]:
        timeline: list[dict] = []
        for metric_date in self._date_range(date_from, date_to):
            metrics = self._daily_metric_map(metric_date, platform)
            timeline.append(
                {
                    "date": metric_date.isoformat(),
                    "likes": int(metrics.get("likes", 0)),
                    "comments": int(metrics.get("comments", 0)),
                    "shares": int(metrics.get("shares", 0)),
                    "total_engagement": int(metrics.get("total_engagement", 0)),
                    "avg_engagement": round(metrics.get("avg_engagement", 0.0), 2),
                }
            )
        return timeline

    def _update_daily_metrics(self, post: Post) -> None:
        metric_date = post.created_at.date()
        engagement = self._engagement_score(post)
        increments = {
            "total_posts": 1.0,
            "likes": float(post.likes_count),
            "comments": float(post.comments_count),
            "shares": float(post.shares_count),
            "total_engagement": float(engagement),
            "sentiment_sum": float(post.sentiment_compound or 0.0),
            f"{post.sentiment_label or 'neutral'}_count": 1.0,
        }
        current = self._daily_metric_map(metric_date, post.platform)
        updated = current.copy()
        for metric, increment in increments.items():
            updated[metric] = updated.get(metric, 0.0) + increment
        total_posts = max(updated.get("total_posts", 0.0), 1.0)
        updated["avg_sentiment"] = updated.get("sentiment_sum", 0.0) / total_posts
        updated["avg_engagement"] = updated.get("total_engagement", 0.0) / total_posts
        self._daily_metric_cache[(metric_date, post.platform)] = updated.copy()
        for metric, value in updated.items():
            self.session.execute(
                """
                INSERT INTO daily_metrics (metric_date, platform, metric, value)
                VALUES (%s, %s, %s, %s)
                """,
                (metric_date, post.platform, metric, float(value)),
            )

    def _daily_metric_map(self, metric_date: date, platform: str) -> dict[str, float]:
        cache_key = (metric_date, platform)
        if cache_key in self._daily_metric_cache:
            return self._daily_metric_cache[cache_key].copy()
        rows = self.session.execute(
            "SELECT metric, value FROM daily_metrics WHERE metric_date = %s AND platform = %s",
            (metric_date, platform),
        )
        metrics = {row.metric: float(row.value or 0.0) for row in rows}
        self._daily_metric_cache[cache_key] = metrics
        return metrics.copy()

    def _date_range(self, date_from: date, date_to: date):
        current = date_from
        while current <= date_to:
            yield current
            current += timedelta(days=1)

    def _engagement_score(self, post: Post) -> int:
        return post.likes_count + post.comments_count * 2 + post.shares_count * 3
