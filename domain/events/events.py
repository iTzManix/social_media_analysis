from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from uuid import UUID, uuid4


@dataclass
class DomainEvent:
    event_id: UUID
    event_type: str
    occurred_at: datetime
    payload: dict

    @classmethod
    def create(cls, event_type: str, payload: dict) -> "DomainEvent":
        return cls(uuid4(), event_type, datetime.now(timezone.utc), payload)

    def to_dict(self) -> dict:
        data = asdict(self)
        data["event_id"] = str(self.event_id)
        data["occurred_at"] = self.occurred_at.isoformat()
        return data


class PostCreated(DomainEvent):
    pass


class EngagementUpdated(DomainEvent):
    pass


class SentimentAnalyzed(DomainEvent):
    pass


class TrendUpdated(DomainEvent):
    pass
