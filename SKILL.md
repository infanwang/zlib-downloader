---
name: zlib-downloader
description: Z-Library 文档自动下载工具。根据主题和关键字搜索 zlib 书库，建立 topic 收藏，下载前30本相关书籍。使用 when user mentions "下载zlib", "zlibrary", "电子书下载", "zlib书籍".
license: MIT
compatibility: Requires Python 3.10+, Selenium, Chromium browser
metadata:
  author: cloudpeak
  version: 1.0.0
  category: productivity
  tags: [zlib, zlibrary, ebook, download, books]
---

# Z-Library 文档自动下载工具

根据主题和关键字搜索 Z-Library 书库，建立 topic 收藏，下载前30本相关书籍。

## 功能特性

- **主题搜索**: 按关键词批量搜索
- **收藏管理**: 自动建立 topic 收藏
- **批量下载**: 每个主题下载前30本
- **多帐号支持**: 依次尝试多个登录帐号
- **镜像切换**: 支持多个 Z-Library 镜像站点
- **限速控制**: 防止被封禁

## 快速开始

### 1. 配置

编辑 `config.yaml`：

```yaml
download_dir: ~/zlib-downloads
mirrors:
  - https://zh.z-library.se
  - https://zh.zxxx.ru
accounts:
  - email: "your@email.com"
    password: "yourpassword"
topics:
  - name: "人工智能"
    keywords: ["人工智能", "机器学习", "深度学习"]
    max_books: 30
```

### 2. 运行

```bash
# 下载所有主题
python scripts/downloader.py

# 下载指定主题
python scripts/downloader.py -t "Python编程" -k "Python" "编程" "教程"

# 列出所有主题
python scripts/downloader.py --list-topics
```

## 目录结构

```
zlib-downloads/
├── collections/           # 收藏目录
│   ├── 人工智能.json
│   └── 计算机科学.json
├── 书籍文件/              # 下载的书籍
│   ├── 书名1.pdf
│   └── 书名2.epub
└── config.yaml            # 配置文件
```

## 镜像站点

| 镜像 | 说明 |
|------|------|
| zh.z-library.se | 主站 |
| zh.zxxx.ru | 国内镜像（beijing/tianjin/shanghai等） |
| zh.z-lib.me | 备用镜像 |
| zh.z-lib.is | 备用镜像 |
