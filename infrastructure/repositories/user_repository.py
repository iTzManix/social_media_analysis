from uuid import UUID

from domain.entities.user import User


class UserRepository:
    def __init__(self, session=None) -> None:
        from infrastructure.cassandra.connection import get_cassandra_session

        self.session = session or get_cassandra_session()

    def save(self, user: User) -> None:
        self.session.execute(
            """
            INSERT INTO users (
              user_id, username, display_name, bio, avatar_url,
              followers_count, verified, region, registered_at, platform
            ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """,
            (
                user.user_id,
                user.username,
                user.display_name,
                user.bio,
                user.avatar_url,
                user.followers_count,
                user.verified,
                user.region,
                user.registered_at,
                user.platform,
            ),
        )

    def get_by_id(self, user_id: str | UUID) -> dict | None:
        row = self.session.execute("SELECT * FROM users WHERE user_id = %s", (UUID(str(user_id)),)).one()
        return dict(row._asdict()) if row else None
