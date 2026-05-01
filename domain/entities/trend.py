from dataclasses import asdict, dataclass
from datetime import datetime
from uuid import UUID


@dataclass
class Trend:
    trend_id: UUID
    hashtag: str
    period_start: datetime
    period_end: datetime
    score: float
    growth_velocity: float
    category: str = "general"
    platform: str = "all"

    def to_dict(self) -> dict:
        data = asdict(self)
        data["trend_id"] = str(self.trend_id)
        data["period_start"] = self.period_start.isoformat()
        data["period_end"] = self.period_end.isoformat()
        return data
