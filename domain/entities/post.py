from dataclasses import asdict, dataclass
from datetime import datetime
from uuid import UUID


@dataclass
class Post:
    post_id: UUID
    user_id: UUID
    content: str
    created_at: datetime
    platform: str
    hashtags: list[str]
    likes_count: int = 0
    comments_count: int = 0
    shares_count: int = 0
    source_url: str = ""
    raw_source: str = ""
    sentiment_label: str | None = None
    sentiment_compound: float | None = None
    sentiment_negative: float | None = None
    sentiment_neutral: float | None = None
    sentiment_positive: float | None = None

    def to_dict(self) -> dict:
        data = asdict(self)
        data["post_id"] = str(self.post_id)
        data["user_id"] = str(self.user_id)
        data["created_at"] = self.created_at.isoformat()
        return data
