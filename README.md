# 🌳 TreeLog - 树状速记 CLI 工具

轻量级终端速记工具，用标签树组织你的灵感。

## 功能

- ✍️ **速记** — 文字、图片、音频、视频记录
- 🏷️ **标签树** — 层级标签组织，`#工作/项目A` 格式
- 🔍 **搜索** — 全文关键词搜索，结果高亮
- 📊 **统计** — 概览、热力图、标签分布
- 📅 **日记** — 按日汇总，时光轴展示

## 安装

```bash
# 克隆项目
git clone https://github.com/yourusername/treelog.git
cd treelog

# 安装依赖
pip install -r requirements.txt

# 或直接安装 rich
pip install rich
```

## 使用

### 添加记录

```bash
# 纯文字
python treelog.py add "今天完成了需求评审 #工作/项目A"

# 带媒体文件
python treelog.py add "会议白板" -m /path/to/photo.jpg

# 无标签，自动归入"日常"
python treelog.py add "今天天气不错"
```

### 查看记录

```bash
# 全部记录（最近20条）
python treelog.py list

# 按标签筛选
python treelog.py list -t 工作
python treelog.py list -t 工作/项目A

# 限制条数
python treelog.py list -n 10
```

### 查看详情

```bash
python treelog.py show <record_id>
```

### 标签树

```bash
python treelog.py tree
```

### 搜索

```bash
python treelog.py search "需求评审"
```

### 统计

```bash
python treelog.py stats
```

### 日记摘要

```bash
python treelog.py summary            # 今日
python treelog.py summary 2024-01-15 # 指定日期
```

## 数据存储

```
treelog/
├── data/
│   ├── records.json   # 记录数据
│   └── tags.json      # 标签收藏
└── media/             # 媒体文件
```

## 命令参考

| 命令 | 说明 |
|---|---|
| `add <内容>` | 添加记录 |
| `add -m <文件>` | 添加带媒体的记录 |
| `list [-t 标签] [-n 数量]` | 查看记录列表 |
| `show <ID>` | 查看记录详情 |
| `tree` | 展示标签树 |
| `search <关键词>` | 搜索记录 |
| `stats` | 统计信息 |
| `summary [日期]` | 日记摘要 |

## 标签格式

使用 `#` 添加标签，`/` 表示层级：

```bash
# 一级标签
python treelog.py add "跑步 #健康"

# 二级标签
python treelog.py add "学习了 Python #学习/编程"

# 多级标签
python treelog.py add "项目A需求 #工作/项目A/需求"
```

无标签的记录自动归入"日常"。

## 贡献

欢迎提交 Issue 和 Pull Request！

## License

MIT
