from dataclasses import asdict, dataclass
from datetime import date


@dataclass
class DailyMetric:
    metric_date: date
    platform: str
    metric: str
    value: float

    def to_dict(self) -> dict:
        data = asdict(self)
        data["metric_date"] = self.metric_date.isoformat()
        return data
