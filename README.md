# Z-Library 文档自动下载工具

根据主题和关键字搜索 Z-Library 书库，建立 topic 收藏，下载前30本相关书籍。

## 功能特性

- **主题搜索**: 按关键词批量搜索 Z-Library
- **收藏管理**: 自动建立 topic 收藏（JSON 格式）
- **批量下载**: 每个主题下载前30本相关书籍
- **多帐号支持**: 依次尝试多个登录帐号
- **镜像切换**: 支持多个 Z-Library 镜像站点
- **限速控制**: 防止被封禁

## 安装依赖

```bash
pip install selenium pyyaml requests
```

## 快速开始

### 1. 配置帐号和主题

编辑 `config.yaml`：

```yaml
download_dir: ~/zlib-downloads

# 镜像站点
mirrors:
  - https://zh.z-library.se
  - https://zh.zxxx.ru

# 帐号列表
accounts:
  - email: "your@email.com"
    password: "yourpassword"

# 搜索主题
topics:
  - name: "人工智能"
    keywords:
      - "人工智能"
      - "机器学习"
      - "深度学习"
    max_books: 30
```

### 2. 运行

```bash
# 下载所有主题
python scripts/downloader.py

# 下载指定主题
python scripts/downloader.py -t "Python编程" -k "Python" "编程"

# 列出所有主题
python scripts/downloader.py --list-topics
```

## 输出结构

```
~/zlib-downloads/
├── collections/           # 收藏目录
│   ├── 人工智能.json
│   └── 计算机科学.json
├── 书名1.pdf              # 下载的书籍
├── 书名2.epub
└── ...
```

## 收藏格式

```json
{
  "topic": "人工智能",
  "created_at": "2026-07-20T00:00:00Z",
  "books": [
    {
      "title": "机器学习实战",
      "author": "Peter Harrington",
      "language": "Chinese",
      "year": "2019",
      "url": "https://..."
    }
  ]
}
```

## 镜像站点

| 镜像 | 说明 |
|------|------|
| zh.z-library.se | 主站 |
| zh.zxxx.ru | 国内镜像（城市拼音） |
| zh.z-lib.me | 备用镜像 |
| zh.z-lib.is | 备用镜像 |

## License

MIT
