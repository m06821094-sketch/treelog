"""数据模型定义"""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field, asdict
from datetime import datetime, timezone
from typing import Optional


def generate_id() -> str:
    """使用时间戳 + 随机后缀生成唯一 ID"""
    ts = datetime.now(timezone.utc).strftime("%Y%m%d%H%M%S")
    suffix = uuid.uuid4().hex[:6]
    return f"{ts}_{suffix}"


@dataclass
class Record:
    """一条速记记录"""

    id: str = ""
    content: str = ""
    tags: list[str] = field(default_factory=list)
    media_type: str = "text"  # text / image / audio / video
    media_path: Optional[str] = None
    created_at: str = ""

    def __post_init__(self):
        if not self.id:
            self.id = generate_id()
        if not self.created_at:
            self.created_at = datetime.now(timezone.utc).isoformat()

    def to_dict(self) -> dict:
        """序列化为字典（用于 JSON 存储）"""
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict) -> "Record":
        """从字典反序列化"""
        return cls(**{k: v for k, v in data.items() if k in cls.__dataclass_fields__})


@dataclass
class TagNode:
    """标签树节点"""

    name: str
    children: list["TagNode"] = field(default_factory=list)
    count: int = 0

    def to_dict(self) -> dict:
        """序列化为字典"""
        return {
            "name": self.name,
            "children": [c.to_dict() for c in self.children],
            "count": self.count,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "TagNode":
        """从字典反序列化"""
        return cls(
            name=data["name"],
            children=[cls.from_dict(c) for c in data.get("children", [])],
            count=data.get("count", 0),
        )

    def __repr__(self):
        return f"TagNode({self.name}, count={self.count})"
