"""标签工具函数"""

from __future__ import annotations

from collections import Counter, defaultdict
from typing import Any

from .models import TagNode


def build_tag_tree(records: list[dict]) -> list[TagNode]:
    """
    从记录列表构建标签树

    返回根节点列表，包含：
    - 全部（总数）
    - 日常（无自定义标签的记录）
    - 其他一级标签及其子树
    """
    if not records:
        return [TagNode(name="🌳 全部", count=0)]

    total = len(records)

    # 统计各标签路径出现次数
    tag_counter: Counter = Counter()
    daily_count = 0

    for record in records:
        tags = record.get("tags", [])
        if not tags:
            daily_count += 1
            continue
        for tag in tags:
            tag_counter[tag] += 1

    # 构建子树列表
    children: list[TagNode] = []

    # 日常节点
    if daily_count > 0:
        children.append(TagNode(name="📅 日常", count=daily_count))

    # 找出所有一级标签
    first_level: set[str] = set()
    for tag in tag_counter:
        first_level.add(tag.split("/")[0])

    # 对每个一级标签构建子树
    for level1 in sorted(first_level):
        node = _build_subtree(level1, tag_counter)
        children.append(node)

    return [TagNode(name="🌳 全部", count=total, children=children)]


def _build_subtree(root: str, counter: Counter) -> TagNode:
    """递归构建子树"""
    node = TagNode(name=root, count=0, children=[])

    # 统计直接子节点
    children_counter: Counter = Counter()
    node.count = 0

    for tag, count in counter.items():
        parts = tag.split("/")
        if parts[0] == root:
            if len(parts) == 1:
                # 叶子节点，直接累加
                node.count += count
            else:
                # 有子节点，按剩余部分聚合
                child_key = "/".join(parts[1:])
                children_counter[child_key] += count

    # 递归构建子节点
    for child_key in sorted(children_counter.keys()):
        child_node = _build_subtree(child_key, children_counter)
        node.children.append(child_node)

    return node


def render_tag_tree(nodes: list[TagNode], prefix: str = "", is_last: bool = True) -> None:
    """用 rich 渲染标签树"""
    from rich.console import Console
    console = Console()

    for i, node in enumerate(nodes):
        is_last_node = (i == len(nodes) - 1)
        connector = "└── " if is_last_node else "├── "
        extension = "    " if is_last_node else "│   "

        if prefix == "":
            # 根节点直接显示
            console.print(f"[bold green]{node.name} ({node.count})[/bold green]")
        else:
            console.print(f"{prefix}{connector}[green]{node.name}[/green] [dim]({node.count})[/dim]")

        if node.children:
            render_tag_tree(node.children, prefix + extension, is_last_node)
