#!/usr/bin/env python3
"""
Z-Library 文档自动下载工具
功能：
1. 根据主题和关键字搜索 zlib 书库
2. 建立 topic 收藏
3. 下载前30本相关书籍
4. 登录帐号依次尝试
5. 支持多镜像站点切换
"""

import json
import os
import re
import sys
import time
import hashlib
import yaml
from datetime import datetime, timezone
from pathlib import Path
from typing import List, Dict, Optional, Tuple
from urllib.parse import urljoin, quote

from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC


# ========== 配置 ==========

def load_config(config_path: str = None) -> dict:
    if config_path is None:
        # 查找 config.yaml: 先查 scripts 目录，再查父目录
        script_dir = Path(__file__).parent
        config_path = script_dir / "config.yaml"
        if not config_path.exists():
            config_path = script_dir.parent / "config.yaml"
    with open(config_path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


# ========== 浏览器 ==========

def create_driver(headless=False):
    """创建 WebDriver"""
    options = Options()
    if headless:
        options.add_argument("--headless=new")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--disable-gpu")
    options.add_argument("--window-size=1280,800")
    options.add_argument("--disable-blink-features=AutomationControlled")
    options.add_experimental_option("excludeSwitches", ["enable-automation"])

    chrome = "/snap/chromium/current/usr/lib/chromium-browser/chrome"
    chromedriver = "/snap/chromium/current/usr/lib/chromium-browser/chromedriver"
    if os.path.exists(chrome) and os.path.exists(chromedriver):
        options.binary_location = chrome
        service = Service(executable_path=chromedriver)
        driver = webdriver.Chrome(service=service, options=options)
    else:
        raise Exception("未找到 Chrome/Chromium 浏览器")

    driver.execute_cdp_cmd("Page.addScriptToEvaluateOnNewDocument", {
        "source": "Object.defineProperty(navigator, 'webdriver', {get: () => undefined});"
    })
    return driver


# ========== 登录 ==========

def try_login(driver, mirror: str, email: str, password: str) -> bool:
    """尝试登录 Z-Library"""
    try:
        login_url = f"{mirror}/login"
        driver.get(login_url)
        time.sleep(3)

        # 查找邮箱输入框
        email_input = driver.find_element(By.CSS_SELECTOR, 'input[type="email"], input[name="email"], input[placeholder*="邮箱"], input[placeholder*="email"]')
        email_input.clear()
        email_input.send_keys(email)

        # 查找密码输入框
        pwd_input = driver.find_element(By.CSS_SELECTOR, 'input[type="password"], input[name="password"]')
        pwd_input.clear()
        pwd_input.send_keys(password)

        # 点击登录按钮
        login_btn = driver.find_element(By.CSS_SELECTOR, 'button[type="submit"], input[type="submit"]')
        login_btn.click()

        time.sleep(3)

        # 检查是否登录成功
        current_url = driver.current_url
        if "login" not in current_url.lower():
            print(f"  [✓] 登录成功: {email}")
            return True
        else:
            print(f"  [✗] 登录失败: {email}")
            return False

    except Exception as e:
        print(f"  [!] 登录异常: {e}")
        return False


def login_with_accounts(driver, config: dict) -> Tuple[bool, str]:
    """依次尝试所有帐号登录"""
    accounts = config.get("accounts", [])
    mirrors = config.get("mirrors", [])

    for mirror in mirrors:
        print(f"\n[i] 尝试镜像: {mirror}")
        for account in accounts:
            email = account.get("email", "")
            password = account.get("password", "")
            if try_login(driver, mirror, email, password):
                return True, mirror

    return False, ""


# ========== 搜索 ==========

def search_books(driver, mirror: str, keyword: str, max_results: int = 30) -> List[Dict]:
    """搜索书籍"""
    books = []
    try:
        search_url = f"{mirror}/s/{quote(keyword)}"
        driver.get(search_url)
        time.sleep(3)

        # 提取搜索结果
        results = driver.execute_script("""
            const books = [];
            // Z-Library 的搜索结果通常在 bookRow 或类似容器中
            const selectors = [
                '.bookRow',
                '.itemFullText',
                '[class*="book"]',
                '.resItem',
            ];
            
            for (const sel of selectors) {
                const items = document.querySelectorAll(sel);
                if (items.length > 0) {
                    items.forEach(item => {
                        const titleEl = item.querySelector('a[href*="/book/"], h3 a, .title a, a[itemprop="name"]');
                        const authorEl = item.querySelector('[itemprop="author"], .author, .bookAuthor');
                        const langEl = item.querySelector('[itemprop="inLanguage"], .language');
                        const yearEl = item.querySelector('[itemprop="datePublished"], .year');
                        const sizeEl = item.querySelector('.size, .fileSize');
                        
                        if (titleEl) {
                            const title = titleEl.innerText.trim();
                            const href = titleEl.getAttribute('href') || '';
                            const author = authorEl ? authorEl.innerText.trim() : '';
                            const lang = langEl ? langEl.innerText.trim() : '';
                            const year = yearEl ? yearEl.innerText.trim() : '';
                            const size = sizeEl ? sizeEl.innerText.trim() : '';
                            
                            books.push({
                                title: title,
                                author: author,
                                language: lang,
                                year: year,
                                size: size,
                                url: href.startsWith('http') ? href : mirror + href,
                            });
                        }
                    });
                    break;
                }
            }
            
            return books;
        """) or []

        print(f"  [i] 搜索 '{keyword}' 找到 {len(results)} 本")
        books.extend(results[:max_results])

    except Exception as e:
        print(f"  [!] 搜索失败: {e}")

    return books


# ========== 下载 ==========

def download_book(driver, book: Dict, download_dir: Path) -> bool:
    """下载单本书"""
    try:
        book_url = book.get("url", "")
        if not book_url:
            return False

        driver.get(book_url)
        time.sleep(3)

        # 查找下载按钮
        download_selectors = [
            'a[href*="download"]',
            'button:has-text("下载")',
            'a:has-text("Download")',
            '.downloadBtn',
            '[class*="download"]',
        ]

        for sel in download_selectors:
            try:
                btn = driver.find_element(By.CSS_SELECTOR, sel)
                if btn.is_displayed():
                    # 获取下载链接
                    href = btn.get_attribute("href")
                    if href:
                        # 使用 requests 下载
                        import requests
                        response = requests.get(href, stream=True, timeout=30)
                        if response.status_code == 200:
                            # 生成文件名
                            title = book.get("title", "unknown")
                            safe_title = re.sub(r'[<>:"/\\|?*]', '_', title)[:100]
                            ext = ".pdf"  # 默认
                            content_type = response.headers.get("content-type", "")
                            if "epub" in content_type:
                                ext = ".epub"
                            elif "mobi" in content_type:
                                ext = ".mobi"

                            filepath = download_dir / f"{safe_title}{ext}"
                            with open(filepath, "wb") as f:
                                for chunk in response.iter_content(chunk_size=8192):
                                    f.write(chunk)

                            print(f"  [✓] 下载完成: {safe_title}{ext}")
                            return True
                    break
            except:
                continue

        print(f"  [✗] 未找到下载按钮: {book.get('title', '')[:30]}")
        return False

    except Exception as e:
        print(f"  [!] 下载失败: {e}")
        return False


# ========== 收藏管理 ==========

def save_collection(config: dict, topic: str, books: List[Dict]):
    """保存收藏"""
    download_dir = Path(os.path.expanduser(config.get("download_dir", "~/zlib-downloads")))
    collection_dir = download_dir / "collections"
    collection_dir.mkdir(parents=True, exist_ok=True)

    safe_topic = re.sub(r'[<>:"/\\|?*]', '_', topic)
    collection_file = collection_dir / f"{safe_topic}.json"

    data = {
        "topic": topic,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "books": books,
    }

    with open(collection_file, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

    print(f"  [✓] 收藏已保存: {collection_file}")


# ========== 主流程 ==========

def run_downloader(config: dict, topic: str = None, keywords: List[str] = None):
    """执行下载流程"""
    download_dir = Path(os.path.expanduser(config.get("download_dir", "~/zlib-downloads")))
    download_dir.mkdir(parents=True, exist_ok=True)

    print("=" * 60)
    print("  Z-Library 文档自动下载工具")
    print("=" * 60)

    # 创建浏览器
    print("\n[i] 启动浏览器...")
    driver = create_driver(headless=False)

    try:
        # 登录
        print("\n【阶段1】登录")
        print("-" * 50)

        logged_in, mirror = login_with_accounts(driver, config)
        if not logged_in:
            print("[✗] 所有帐号登录失败")
            return

        print(f"[✓] 使用镜像: {mirror}")

        # 确定搜索主题
        if topic and keywords:
            topics_to_search = [{"name": topic, "keywords": keywords, "max_books": 30}]
        else:
            topics_to_search = config.get("topics", [])

        # 搜索并下载
        all_books = []
        for topic_config in topics_to_search:
            topic_name = topic_config.get("name", "")
            topic_keywords = topic_config.get("keywords", [])
            max_books = topic_config.get("max_books", 30)

            print(f"\n【阶段2】搜索主题: {topic_name}")
            print("-" * 50)

            topic_books = []
            for keyword in topic_keywords:
                print(f"\n[i] 搜索: {keyword}")
                books = search_books(driver, mirror, keyword, max_results=10)
                topic_books.extend(books)

            # 去重
            seen_titles = set()
            unique_books = []
            for book in topic_books:
                if book["title"] not in seen_titles:
                    seen_titles.add(book["title"])
                    unique_books.append(book)

            topic_books = unique_books[:max_books]
            print(f"\n[i] 主题 '{topic_name}' 共找到 {len(topic_books)} 本不重复书籍")

            # 下载
            print(f"\n【阶段3】下载书籍")
            print("-" * 50)

            downloaded = 0
            for i, book in enumerate(topic_books):
                print(f"\n[{i+1}/{len(topic_books)}] {book['title'][:50]}...")
                if download_book(driver, book, download_dir):
                    downloaded += 1
                time.sleep(2)  # 限速

            print(f"\n[i] 下载完成: {downloaded}/{len(topic_books)}")

            # 保存收藏
            save_collection(config, topic_name, topic_books)
            all_books.extend(topic_books)

        # 最终统计
        print("\n" + "=" * 60)
        print("  下载完成")
        print("=" * 60)
        print(f"  主题数: {len(topics_to_search)}")
        print(f"  总书籍: {len(all_books)}")
        print(f"  下载目录: {download_dir}")

    finally:
        driver.quit()


# ========== 命令行 ==========

def main():
    import argparse
    parser = argparse.ArgumentParser(description="Z-Library 文档自动下载工具")
    parser.add_argument("--topic", "-t", help="搜索主题")
    parser.add_argument("--keywords", "-k", nargs="+", help="搜索关键字")
    parser.add_argument("--config", "-c", help="配置文件路径")
    parser.add_argument("--list-topics", action="store_true", help="列出所有主题")
    args = parser.parse_args()

    config = load_config(args.config)

    if args.list_topics:
        topics = config.get("topics", [])
        print("可用主题:")
        for t in topics:
            print(f"  - {t['name']}: {', '.join(t.get('keywords', []))}")
        return

    if args.topic and args.keywords:
        run_downloader(config, topic=args.topic, keywords=args.keywords)
    else:
        run_downloader(config)


if __name__ == "__main__":
    main()
