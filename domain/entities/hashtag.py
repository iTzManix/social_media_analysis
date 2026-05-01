from dataclasses import asdict, dataclass
from datetime import datetime


@dataclass
class Hashtag:
    hashtag_text: str
    primary_language: str = "unknown"
    category: str = "general"
    total_uses: int = 0
    last_updated: datetime | None = None

    def to_dict(self) -> dict:
        data = asdict(self)
        data["last_updated"] = self.last_updated.isoformat() if self.last_updated else None
        return data
