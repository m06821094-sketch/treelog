"""JSON 文件存储层"""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

from .models import Record


class Storage:
    """本地 JSON 存储管理器"""

    def __init__(self, data_dir: str | None = None):
        """初始化存储，自动创建 data/ 和 media/ 目录"""
        self.data_dir = Path(data_dir) if data_dir else Path(__file__).parent.parent / "data"
        self.media_dir = self.data_dir.parent / "media"

        # 自动创建目录
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.media_dir.mkdir(parents=True, exist_ok=True)

        self.records_file = self.data_dir / "records.json"
        self.tags_file = self.data_dir / "tags.json"

    # ---- 记录操作 ----

    def load_records(self) -> list[dict]:
        """加载所有记录"""
        if not self.records_file.exists():
            return []
        with open(self.records_file, "r", encoding="utf-8") as f:
            return json.load(f)

    def save_records(self, records: list[dict]) -> None:
        """保存所有记录"""
        with open(self.records_file, "w", encoding="utf-8") as f:
            json.dump(records, f, ensure_ascii=False, indent=2)

    def add_record(self, record: Record) -> None:
        """追加一条记录"""
        records = self.load_records()
        records.append(record.to_dict())
        self.save_records(records)

    def delete_record(self, record_id: str) -> bool:
        """删除指定记录，返回是否成功"""
        records = self.load_records()
        before = len(records)
        records = [r for r in records if r.get("id") != record_id]
        if len(records) < before:
            self.save_records(records)
            return True
        return False

    # ---- 标签收藏操作 ----

    def load_tags(self) -> dict[str, Any]:
        """加载标签收藏"""
        if not self.tags_file.exists():
            return {}
        with open(self.tags_file, "r", encoding="utf-8") as f:
            return json.load(f)

    def save_tags(self, tags: dict[str, Any]) -> None:
        """保存标签收藏"""
        with open(self.tags_file, "w", encoding="utf-8") as f:
            json.dump(tags, f, ensure_ascii=False, indent=2)

    # ---- 媒体操作 ----

    def get_media_dir(self) -> Path:
        """获取媒体目录路径"""
        return self.media_dir

    def media_file_exists(self, rel_path: str) -> bool:
        """检查媒体文件是否存在"""
        return (self.media_dir / rel_path).exists()
