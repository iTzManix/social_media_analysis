from collections import Counter, defaultdict, deque
from datetime import datetime, timedelta, timezone
from uuid import uuid5, NAMESPACE_URL

from domain.entities.post import Post
from domain.entities.trend import Trend


class TrendDetectionService:
    def __init__(self, window_minutes: int = 60) -> None:
        self.window = timedelta(minutes=window_minutes)
        self.events: deque[tuple[datetime, str, str]] = deque()
        self.previous_counts: dict[str, int] = defaultdict(int)

    def register_post(self, post: Post) -> list[Trend]:
        now = post.created_at or datetime.now(timezone.utc)
        for hashtag in post.hashtags:
            self.events.append((now, post.platform, hashtag))
        self._evict_old(now)
        return self.detect_trends(now, platform=post.platform)

    def detect_trends(self, now: datetime | None = None, platform: str = "all", limit: int = 5) -> list[Trend]:
        now = now or datetime.now(timezone.utc)
        period_start = now - self.window
        counts = Counter(
            hashtag
            for event_time, event_platform, hashtag in self.events
            if event_time >= period_start and (platform == "all" or event_platform == platform)
        )
        trends: list[Trend] = []
        for hashtag, count in counts.most_common(limit):
            previous = self.previous_counts.get(f"{platform}:{hashtag}", 0)
            growth = float(count - previous)
            trend_id = uuid5(NAMESPACE_URL, f"{platform}:{hashtag}:{period_start.isoformat()}")
            trends.append(
                Trend(
                    trend_id=trend_id,
                    hashtag=hashtag,
                    period_start=period_start,
                    period_end=now,
                    score=float(count),
                    growth_velocity=growth / max(self.window.total_seconds(), 1),
                    platform=platform,
                )
            )
            self.previous_counts[f"{platform}:{hashtag}"] = count
        return trends

    def _evict_old(self, now: datetime) -> None:
        cutoff = now - self.window
        while self.events and self.events[0][0] < cutoff:
            self.events.popleft()
