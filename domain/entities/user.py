from dataclasses import asdict, dataclass
from datetime import datetime
from uuid import UUID


@dataclass
class User:
    user_id: UUID
    username: str
    display_name: str = ""
    bio: str = ""
    avatar_url: str = ""
    followers_count: int = 0
    verified: bool = False
    region: str = ""
    registered_at: datetime | None = None
    platform: str = ""

    def to_dict(self) -> dict:
        data = asdict(self)
        data["user_id"] = str(self.user_id)
        data["registered_at"] = self.registered_at.isoformat() if self.registered_at else None
        return data
