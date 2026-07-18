from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime


@dataclass
class Article:
    slug: str
    title: str
    body: str
    author_id: int
    description: str = ""
    tag_list: list[str] = field(default_factory=list)
    favorited_by: set[int] = field(default_factory=set)
    id: int | None = None
    created_at: datetime = field(default_factory=lambda: datetime.now(UTC))
    updated_at: datetime | None = None

    def __post_init__(self) -> None:
        if not self.slug:
            raise ValueError("slug is required")
        if not self.title:
            raise ValueError("title is required")

    @property
    def favorites_count(self) -> int:
        return len(self.favorited_by)

    def is_favorited_by(self, user_id: int) -> bool:
        return user_id in self.favorited_by
