from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import re
from uuid import UUID, uuid5, NAMESPACE_URL

from domain.aggregates.social_event import SocialEvent
from domain.entities.post import Post
from domain.entities.user import User


class NormalizationService:
    _word_pattern = re.compile(r"[A-Za-z][A-Za-z0-9_]{3,}")
    _stopwords = {
        "about", "after", "album", "because", "being", "could", "from", "have", "into",
        "more", "their", "there", "these", "this", "that", "they", "were", "what",
        "when", "where", "while", "with", "would", "your",
    }

    def normalize_twitter_row(self, row: dict) -> SocialEvent:
        created_at = self._parse_datetime(row.get("created_at"))
        author = (row.get("original_author") or "twitter_unknown").strip()
        user_id = self._deterministic_uuid(f"twitter:user:{author}")
        post_id = self._deterministic_uuid(
            f"twitter:post:{row.get('created_at')}:{author}:{row.get('original_text') or row.get('clean_tweet')}"
        )
        content = (row.get("original_text") or row.get("clean_tweet") or "").strip()
        hashtags = self._parse_hashtags(row.get("hashtags") or "")

        post = Post(
            post_id=post_id,
            user_id=user_id,
            content=content,
            created_at=created_at,
            platform="twitter",
            hashtags=hashtags,
            likes_count=self._to_int(row.get("favorite_count")),
            comments_count=0,
            shares_count=self._to_int(row.get("retweet_count")),
            raw_source="twitter_covid_dataset",
            sentiment_label=self._normalize_sentiment(row.get("sentiment")),
            sentiment_compound=self._to_float(row.get("compound")),
            sentiment_negative=self._to_float(row.get("neg")),
            sentiment_neutral=self._to_float(row.get("neu")),
            sentiment_positive=self._to_float(row.get("pos")),
        )
        user = User(
            user_id=user_id,
            username=author,
            display_name=author,
            region=(row.get("place") or "").strip(),
            registered_at=None,
            platform="twitter",
        )
        return SocialEvent(post=post, user=user)

    def normalize_reddit_row(self, row: dict) -> SocialEvent:
        created_at = self._parse_datetime(row.get("Timestamp"))
        text = (row.get("Text") or "").strip()
        url = (row.get("URL") or "").strip()
        post_id = self._deterministic_uuid(f"reddit:post:{url or self._fingerprint(row)}")
        user_id = self._deterministic_uuid("reddit:user:dataset")
        hashtags = self._derive_reddit_hashtags(text)

        post = Post(
            post_id=post_id,
            user_id=user_id,
            content=text,
            created_at=created_at,
            platform="reddit",
            hashtags=hashtags,
            likes_count=self._to_int(row.get("Score")),
            comments_count=self._to_int(row.get("Comments")),
            shares_count=0,
            source_url=url,
            raw_source="reddit_dataset",
            sentiment_label=self._normalize_sentiment(row.get("Sentiment")),
        )
        user = User(
            user_id=user_id,
            username="reddit_dataset_user",
            display_name="Reddit Dataset",
            registered_at=None,
            platform="reddit",
        )
        return SocialEvent(post=post, user=user)

    def _derive_reddit_hashtags(self, text: str, limit: int = 5) -> list[str]:
        seen: list[str] = []
        for match in self._word_pattern.finditer(text.lower()):
            word = match.group(0).strip("_")
            if word in self._stopwords or word.isdigit() or word in seen:
                continue
            seen.append(word)
            if len(seen) == limit:
                break
        return seen

    def _parse_hashtags(self, value: str) -> list[str]:
        cleaned: list[str] = []
        for token in re.split(r"[,;\s]+", value):
            tag = token.strip().lstrip("#").lower()
            if tag and tag not in cleaned:
                cleaned.append(tag)
        return cleaned

    def _parse_datetime(self, value: str | None) -> datetime:
        if not value:
            return datetime.now(timezone.utc)
        value = value.strip()
        for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d", "%d/%m/%Y %H:%M:%S"):
            try:
                return datetime.strptime(value, fmt).replace(tzinfo=timezone.utc)
            except ValueError:
                continue
        try:
            return datetime.fromisoformat(value.replace("Z", "+00:00"))
        except ValueError:
            return datetime.now(timezone.utc)

    def _normalize_sentiment(self, value: str | None) -> str | None:
        if not value:
            return None
        normalized = value.strip().lower()
        mapping = {
            "pos": "positive",
            "positive": "positive",
            "neg": "negative",
            "negative": "negative",
            "neu": "neutral",
            "neutral": "neutral",
        }
        return mapping.get(normalized, normalized)

    def _to_int(self, value) -> int:
        try:
            return int(float(value or 0))
        except (TypeError, ValueError):
            return 0

    def _to_float(self, value) -> float | None:
        try:
            return float(value)
        except (TypeError, ValueError):
            return None

    def _deterministic_uuid(self, value: str) -> UUID:
        return uuid5(NAMESPACE_URL, value)

    def _fingerprint(self, row: dict) -> str:
        raw = "|".join(f"{key}={row.get(key, '')}" for key in sorted(row))
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()
