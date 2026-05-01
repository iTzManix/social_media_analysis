from dataclasses import dataclass

from domain.entities.post import Post
from domain.entities.user import User


@dataclass
class SocialEvent:
    post: Post
    user: User

    def to_payload(self) -> dict:
        return {"post": self.post.to_dict(), "user": self.user.to_dict()}
