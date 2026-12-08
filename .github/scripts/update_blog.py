#!/usr/bin/env python3
"""从博客 RSS 抓取最新文章，更新 README 中的 blog 区块。

README 中需要预留以下标记（内容会被整体替换）：

    <!--START_SECTION:blog-->
    <!--END_SECTION:blog-->
"""
import re
import sys
import urllib.request
import xml.etree.ElementTree as ET
from email.utils import parsedate_to_datetime

FEED_URL = "https://blog.ispace.top/rss.xml"
BLOG_BASE = "https://blog.ispace.top"
README_FILES = ("README.md", "README_en.md")
MAX_POSTS = 5
START_MARKER = "<!--START_SECTION:blog-->"
END_MARKER = "<!--END_SECTION:blog-->"


def fetch_posts() -> list[str]:
    request = urllib.request.Request(FEED_URL, headers={"User-Agent": "readme-blog-updater"})
    with urllib.request.urlopen(request, timeout=30) as response:
        content = response.read()
    root = ET.fromstring(content)

    posts: list[str] = []
    for item in root.findall("./channel/item")[:MAX_POSTS]:
        title = (item.findtext("title") or "").strip()
        link = (item.findtext("link") or "").strip()
        pub_date = (item.findtext("pubDate") or "").strip()
        if not title or not link:
            continue
        if link.startswith("/"):
            link = BLOG_BASE + link
        try:
            date = parsedate_to_datetime(pub_date).astimezone().strftime("%Y-%m-%d") if pub_date else ""
        except (TypeError, ValueError, OverflowError):
            date = ""
        safe_title = title.replace("[", r"\[").replace("]", r"\]")
        line = f"- [{safe_title}]({link})"
        if date:
            line += f" · {date}"
        posts.append(line)
    return posts


def update_readme(path: str, posts: list[str]) -> bool:
    with open(path, "r", encoding="utf-8") as file:
        content = file.read()
    if START_MARKER not in content or END_MARKER not in content:
        print(f"{path}: 未找到 blog 标记，跳过")
        return False

    block = f"{START_MARKER}\n" + "\n".join(posts) + f"\n{END_MARKER}"
    pattern = re.compile(re.escape(START_MARKER) + r"[\s\S]*?" + re.escape(END_MARKER))
    updated = pattern.sub(lambda _match: block, content)
    if updated == content:
        return False
    with open(path, "w", encoding="utf-8") as file:
        file.write(updated)
    return True


def main() -> int:
    try:
        posts = fetch_posts()
    except Exception as error:  # noqa: BLE001 - 网络/解析失败时不影响其他 README 更新
        print(f"获取博客 RSS 失败，跳过: {error}")
        return 0
    if not posts:
        print("RSS 中没有可用文章，跳过")
        return 0

    changed = [path for path in README_FILES if update_readme(path, posts)]
    print("更新文件:", changed if changed else "无变化")
    return 0


if __name__ == "__main__":
    sys.exit(main())
