"""命令行入口"""

from __future__ import annotations

import argparse
import re
import shutil
import sys
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Optional

from rich.console import Console
from rich.markup import escape
from rich.panel import Panel
from rich.table import Table
from rich.text import Text

from .models import Record
from .storage import Storage
from .tag_utils import build_tag_tree, render_tag_tree

console = Console()

# 标签正则：匹配 #标签 或 #父标签/子标签
TAG_PATTERN = re.compile(r"#([a-zA-Z\u4e00-\u9fa0][a-zA-Z\u4e00-\u9fa00-9_/]*)")

# 媒体扩展名映射
MEDIA_EXT_MAP = {
    ".jpg": "image", ".jpeg": "image", ".png": "image",
    ".gif": "image", ".webp": "image", ".bmp": "image",
    ".mp3": "audio", ".wav": "audio", ".m4a": "audio",
    ".mp4": "video", ".mov": "video", ".avi": "video",
}

# 媒体图标
MEDIA_ICONS = {"text": "", "image": "🖼", "audio": "🎙", "video": "🎬"}


def parse_tags(text: str) -> list[str]:
    """从文本中提取标签，解析为层级列表"""
    matches = TAG_PATTERN.findall(text)
    tags = []
    for match in matches:
        parts = match.split("/")
        tags.extend(parts)
    return tags


def strip_tags(text: str) -> str:
    """移除文本中的标签"""
    return TAG_PATTERN.sub("", text).strip()


def _error(msg: str) -> None:
    """打印错误信息并退出"""
    console.print(f"\n[red]错误：{msg}[/red]")
    sys.exit(1)


def _format_size(size_bytes: int) -> str:
    """格式化文件大小"""
    if size_bytes < 1024:
        return f"{size_bytes} B"
    elif size_bytes < 1024 * 1024:
        return f"{size_bytes / 1024:.1f} KB"
    else:
        return f"{size_bytes / (1024 * 1024):.1f} MB"


def _matches_tag(record_tags: list[str], filter_parts: list[str]) -> bool:
    """检查记录的标签是否匹配筛选条件"""
    if not filter_parts:
        return True
    if len(record_tags) < len(filter_parts):
        return False
    return record_tags[: len(filter_parts)] == filter_parts


# ==================== 命令实现 ====================


def cmd_add(args: argparse.Namespace) -> None:
    """添加一条记录"""
    storage = Storage()
    content = args.content
    media_path = args.media

    # 提取标签
    tags = parse_tags(content)
    if not tags:
        tags = ["日常"]

    # 确定媒体信息
    media_type = "text"
    media_rel = None
    if media_path:
        media_file = Path(media_path)
        if not media_file.exists():
            _error(f"文件不存在: {media_file}")

        ext = media_file.suffix.lower()
        media_type = MEDIA_EXT_MAP.get(ext, "image")

        # 复制到 media/ 目录
        media_dir = storage.get_media_dir()
        stem = media_file.stem
        ts = datetime.now(timezone.utc).strftime("%Y%m%d%H%M%S")
        new_name = f"{ts}_{stem}{ext}"
        dest = media_dir / new_name
        try:
            shutil.copy2(str(media_file), str(dest))
        except (OSError, shutil.Error) as e:
            _error(f"复制媒体文件失败: {e}")
        media_rel = str(dest.relative_to(media_dir))

    # 清理文本中的标签
    clean_content = strip_tags(content)

    # 创建记录
    record = Record(
        content=clean_content,
        tags=tags,
        media_type=media_type,
        media_path=media_rel,
    )
    storage.add_record(record)

    # 输出确认
    tag_str = ", ".join(f"[green]#{t}[/green]" for t in tags)
    media_info = f" [dim]({media_type})[/dim]" if media_type != "text" else ""
    console.print("")
    console.print(Panel(
        f"[bold]{clean_content or '(无文字)'}[/bold]\n"
        f"标签: {tag_str}{media_info}\n"
        f"ID: {record.id}",
        title="[green]✓ 记录已保存[/green]",
        border_style="green",
    ))


def cmd_list(args: argparse.Namespace) -> None:
    """查看记录列表"""
    storage = Storage()
    records = storage.load_records()

    # 按时间倒序
    records.sort(key=lambda r: r.get("created_at", ""), reverse=True)

    # 按标签筛选
    tag_filter = args.tag
    if tag_filter:
        parts = tag_filter.split("/")
        records = [r for r in records if _matches_tag(r.get("tags", []), parts)]

    # 限制数量
    limit = args.limit
    if limit:
        records = records[:limit]

    if not records:
        console.print("[dim]没有找到记录[/dim]")
        return

    # 构建表格
    table = Table(show_header=True, header_style="bold green")
    table.add_column("#", style="dim", width=4)
    table.add_column("时间", width=18)
    table.add_column("标签", width=20)
    table.add_column("内容", width=50)
    table.add_column("媒体", width=6)

    for i, r in enumerate(records, 1):
        tags_str = " > ".join(r.get("tags", []))
        content = (r.get("content", "") or "")[:40]
        media_icon = MEDIA_ICONS.get(r.get("media_type", "text"), "")
        created = r.get("created_at", "")[:19].replace("T", " ")

        table.add_row(
            str(i), created, tags_str, escape(content), media_icon,
        )

    console.print(f"\n共 {len(records)} 条记录\n")
    console.print(table)


def cmd_show(args: argparse.Namespace) -> None:
    """查看单条记录详情"""
    storage = Storage()
    records = storage.load_records()

    record = None
    for r in records:
        if r.get("id") == args.id:
            record = r
            break

    if not record:
        _error(f"未找到记录 {args.id}")

    # 构建详情面板
    lines = []
    lines.append(f"[bold]内容:[/bold] {record.get('content', '(空)')}")
    lines.append(f"[bold]标签:[/bold] {', '.join(f'#' + t for t in record.get('tags', []))}")
    lines.append(f"[bold]类型:[/bold] {record.get('media_type', 'text')}")
    lines.append(f"[bold]时间:[/bold] {record.get('created_at', '')}")

    media_path = record.get("media_path")
    if media_path:
        full_path = str(storage.get_media_dir() / media_path)
        p = Path(full_path)
        if p.exists():
            size = p.stat().st_size
            lines.append(f"[bold]媒体:[/bold] {full_path} ({_format_size(size)})")
        else:
            lines.append(f"[bold]媒体:[/bold] {full_path} [dim](文件不存在)[/dim]")

    console.print("")
    console.print(Panel(
        "\n".join(lines),
        title=f"[blue]记录 {record.get('id')}[/blue]",
        border_style="blue",
    ))


def cmd_tree(args: argparse.Namespace) -> None:
    """展示标签树"""
    storage = Storage()
    records = storage.load_records()
    tree = build_tag_tree(records)
    console.print("")
    render_tag_tree(tree)


def cmd_search(args: argparse.Namespace) -> None:
    """关键词搜索"""
    storage = Storage()
    records = storage.load_records()

    keyword = args.keyword
    results = [
        r for r in records
        if keyword.lower() in (r.get("content", "") or "").lower()
    ]

    if not results:
        console.print(f"[dim]没有找到匹配 \"{escape(keyword)}\" 的记录[/dim]")
        return

    console.print(f"\n找到 [bold green]{len(results)}[/bold green] 条匹配记录\n")

    for i, r in enumerate(results, 1):
        content = r.get("content", "") or ""
        # 高亮关键词
        highlighted = Text()
        lower_content = content.lower()
        lower_keyword = keyword.lower()
        start = 0
        while True:
            idx = lower_content.find(lower_keyword, start)
            if idx == -1:
                highlighted.append(content[start:])
                break
            highlighted.append(content[start:idx])
            highlighted.append(content[idx:idx + len(keyword)], style="bold yellow")
            start = idx + len(keyword)

        tags_str = " > ".join(r.get("tags", []))
        created = (r.get("created_at", "") or "")[:19].replace("T", " ")
        console.print(f"  [dim]{i}. [{created}] {tags_str}[/dim]")
        console.print(f"     {highlighted}")
        console.print("")


def cmd_stats(args: argparse.Namespace) -> None:
    """统计信息"""
    storage = Storage()
    records = storage.load_records()

    if not records:
        console.print("[dim]暂无记录[/dim]")
        return

    total = len(records)

    # 统计
    date_counts: Counter = Counter()
    tag_counts: Counter = Counter()
    media_counts: Counter = Counter()

    for r in records:
        created = r.get("created_at", "")
        if created:
            date_counts[created[:10]] += 1
        for tag in r.get("tags", []):
            tag_counts[tag] += 1
        media_counts[r.get("media_type", "text")] += 1

    # 连续记录天数
    sorted_dates = sorted(date_counts.keys(), reverse=True)
    consecutive = 0
    if sorted_dates:
        expected = datetime.strptime(sorted_dates[0], "%Y-%m-%d").date()
        for d in sorted_dates:
            if datetime.strptime(d, "%Y-%m-%d").date() == expected:
                consecutive += 1
                expected -= timedelta(days=1)
            else:
                break

    # 概览
    console.print("")
    console.print(Panel(
        f"[bold]总记录数:[/bold] {total}\n"
        f"[bold]记录天数:[/bold] {len(date_counts)}\n"
        f"[bold]连续记录:[/bold] {consecutive} 天",
        title="[cyan]📊 统计概览[/cyan]",
        border_style="cyan",
    ))

    # 热力图（近30天）
    today = datetime.now().date()
    console.print("\n[cyan]近30天记录热力图[/cyan]")
    heat = []
    for i in range(29, -1, -1):
        d = today - timedelta(days=i)
        key = d.strftime("%Y-%m-%d")
        count = date_counts.get(key, 0)
        if count == 0:
            heat.append("[dim]·[/dim]")
        elif count == 1:
            heat.append("[green]●[/green]")
        elif count <= 3:
            heat.append("[bold green]●[/bold green]")
        else:
            heat.append("[yellow]●[/yellow]")

    for row_start in range(0, len(heat), 7):
        row = heat[row_start:row_start + 7]
        console.print("  " + " ".join(row))

    # 标签占比
    console.print("\n[cyan]标签分布[/cyan]")
    for tag, count in tag_counts.most_common(10):
        pct = count / total * 100
        bar_len = int(pct / 2)
        bar = "█" * bar_len
        console.print(f"  {tag:<15} {bar} {count} ({pct:.0f}%)")

    # 媒体类型
    console.print("\n[cyan]媒体类型[/cyan]")
    for mtype, count in media_counts.most_common():
        icon = MEDIA_ICONS.get(mtype, "❓")
        console.print(f"  {icon} {mtype:<8} {count}")
    console.print("")


def cmd_summary(args: argparse.Namespace) -> None:
    """日记摘要"""
    storage = Storage()
    records = storage.load_records()

    # 确定日期
    if args.date:
        target_date = args.date
        # 验证日期格式
        try:
            datetime.strptime(target_date, "%Y-%m-%d")
        except ValueError:
            _error(f"日期格式错误，请使用 YYYY-MM-DD，例如: 2024-01-15")
    else:
        target_date = datetime.now().strftime("%Y-%m-%d")

    # 筛选当天的记录
    day_records = [
        r for r in records
        if r.get("created_at", "")[:10] == target_date
    ]

    if not day_records:
        console.print(f"[dim]{target_date} 没有记录[/dim]")
        return

    # 按标签分组
    groups: dict[str, list] = defaultdict(list)
    for r in day_records:
        key = " > ".join(r.get("tags", []))
        groups[key].append(r)

    # 按时间排序
    day_records.sort(key=lambda r: r.get("created_at", ""))

    console.print("")
    console.print(Panel(
        f"[bold]📅 {target_date} 的日记摘要[/bold]\n"
        f"共 {len(day_records)} 条记录",
        border_style="green",
    ))

    for tag, items in groups.items():
        console.print(f"\n  [bold green]🏷 {tag}[/bold green] ({len(items)} 条)")
        for r in items:
            created = (r.get("created_at", "") or "")[:16].replace("T", " ")
            content = (r.get("content", "") or "(空)")[:60]
            media_icon = MEDIA_ICONS.get(r.get("media_type", "text"), "")
            console.print(f"    [dim]{created}[/dim]  {content}{media_icon}")

    console.print("")


# ==================== CLI 入口 ====================


def main() -> None:
    """CLI 入口"""
    parser = argparse.ArgumentParser(
        prog="treelog",
        description="🌳 TreeLog - 树状速记 CLI 工具",
        epilog="示例:\n"
               "  treelog add \"今天完成了需求评审 #工作/项目A\"\n"
               "  treelog add \"会议白板\" -m /path/to/photo.jpg\n"
               "  treelog list -t 工作/项目A -n 10\n"
               "  treelog search \"需求评审\"\n"
               "  treelog stats\n"
               "  treelog summary 2024-01-15",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    subparsers = parser.add_subparsers(dest="command", help="可用命令")

    # add
    add_parser = subparsers.add_parser(
        "add",
        help="添加一条记录",
        epilog='示例: treelog add "今天完成了需求评审 #工作/项目A"',
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    add_parser.add_argument("content", help="记录内容（用 #标签 添加标签）")
    add_parser.add_argument("-m", "--media", help="媒体文件路径（图片/音频/视频）")

    # list
    list_parser = subparsers.add_parser(
        "list",
        help="查看记录列表",
        epilog='示例: treelog list -t 工作/项目A -n 10',
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    list_parser.add_argument("-t", "--tag", help="按标签筛选（支持层级，如 工作/项目A）")
    list_parser.add_argument("-n", "--limit", type=int, default=20, help="显示条数（默认20）")

    # show
    show_parser = subparsers.add_parser(
        "show",
        help="查看单条记录详情",
        epilog='示例: treelog show 20240115120000_abc123',
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    show_parser.add_argument("id", help="记录 ID")

    # tree
    subparsers.add_parser(
        "tree",
        help="展示标签树",
        epilog="示例: treelog tree",
    )

    # search
    search_parser = subparsers.add_parser(
        "search",
        help="关键词搜索",
        epilog='示例: treelog search "需求评审"',
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    search_parser.add_argument("keyword", help="搜索关键词")

    # stats
    subparsers.add_parser(
        "stats",
        help="统计信息（概览 + 热力图 + 分布）",
        epilog="示例: treelog stats",
    )

    # summary
    summary_parser = subparsers.add_parser(
        "summary",
        help="日记摘要",
        epilog='示例: treelog summary  或  treelog summary 2024-01-15',
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    summary_parser.add_argument(
        "date",
        nargs="?",
        default=None,
        help="日期（YYYY-MM-DD），默认今天",
    )

    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        return

    commands = {
        "add": cmd_add,
        "list": cmd_list,
        "show": cmd_show,
        "tree": cmd_tree,
        "search": cmd_search,
        "stats": cmd_stats,
        "summary": cmd_summary,
    }

    try:
        commands[args.command](args)
    except KeyboardInterrupt:
        console.print("\n[yellow]操作已取消[/yellow]")
        sys.exit(130)
    except SystemExit:
        raise
    except Exception as e:
        _error(str(e))


if __name__ == "__main__":
    main()
