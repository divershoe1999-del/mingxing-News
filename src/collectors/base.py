"""采集层基类与通用工具。"""

from __future__ import annotations

from abc import ABC, abstractmethod
from datetime import datetime, timedelta
from email.utils import parsedate_to_datetime
import re
from typing import Iterable

from bs4 import BeautifulSoup
try:
    from defusedxml import ElementTree as ET
except ImportError:  # pragma: no cover
    from xml.etree import ElementTree as ET
import requests

from src.config_loader import AppConfig
from src.models import NewsItem, RegionType, TopicConfig
from src.registry import ModuleRegistry

COLLECTOR_REGISTRY: ModuleRegistry["BaseCollector"] = ModuleRegistry("采集器")


def clean_html(text: str) -> str:
    """去除新闻摘要中的 HTML 标签并规范化空白字符。"""
    if not text:
        return ""
    soup = BeautifulSoup(text, "html.parser")
    cleaned = soup.get_text(" ", strip=True)
    return re.sub(r"\s+", " ", cleaned).strip()


def parse_datetime_flexible(raw: str | int | float | None) -> datetime:
    """尽最大可能将常见日期格式或时间戳转为本地无时区 datetime。"""
    if raw is None or raw == "":
        return datetime.now()

    if isinstance(raw, (int, float)):
        return datetime.fromtimestamp(float(raw))

    raw_str = str(raw).strip()
    if raw_str.isdigit():
        return datetime.fromtimestamp(int(raw_str))

    try:
        dt = parsedate_to_datetime(raw_str)
        if dt.tzinfo is not None:
            return dt.astimezone().replace(tzinfo=None)
        return dt
    except (TypeError, ValueError):
        pass

    normalized = raw_str.replace("Z", "+00:00")
    try:
        dt = datetime.fromisoformat(normalized)
        if dt.tzinfo is not None:
            return dt.astimezone().replace(tzinfo=None)
        return dt
    except ValueError:
        pass

    for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M", "%Y-%m-%d", "%Y/%m/%d %H:%M:%S"):
        try:
            return datetime.strptime(raw_str, fmt)
        except ValueError:
            continue

    return datetime.now()


def parse_rss_xml(
    xml_text: str,
    topic_id: str,
    region: RegionType,
    collector_name: str,
    default_source: str = "RSS",
) -> list[NewsItem]:
    """解析标准 RSS 2.0 或 Atom XML 文本为 NewsItem 列表。"""
    root = ET.fromstring(xml_text)
    items: list[NewsItem] = []

    # RSS 2.0: <rss><channel><item>...
    rss_items = root.findall(".//item")
    for elem in rss_items:
        title = clean_html(elem.findtext("title") or "")
        link = (elem.findtext("link") or "").strip()
        if not title or not link:
            continue

        desc = clean_html(elem.findtext("description") or "")
        pub_raw = elem.findtext("pubDate") or elem.findtext("published")
        published_at = parse_datetime_flexible(pub_raw)

        source_elem = elem.find("source")
        source = (source_elem.text.strip() if source_elem is not None and source_elem.text else "")
        if not source:
            # Bing News RSS 常使用带命名空间的 <News:Source>
            for child in elem:
                if child.tag.lower().endswith("source") and child.text:
                    source = child.text.strip()
                    break
        if not source:
            source = default_source

        items.append(
            NewsItem(
                title=title,
                url=link,
                source=source,
                published_at=published_at,
                topic_id=topic_id,
                region=region,
                summary=desc[:260],
                collector=collector_name,
            )
        )

    if items:
        return items

    # Atom: <feed><entry>...
    atom_entries = root.findall(".//{http://www.w3.org/2005/Atom}entry")
    for entry in atom_entries:
        ns = "{http://www.w3.org/2005/Atom}"
        title = clean_html(entry.findtext(f"{ns}title") or "")
        link_elem = entry.find(f"{ns}link")
        link = link_elem.attrib.get("href", "").strip() if link_elem is not None else ""
        if not title or not link:
            continue

        summary = clean_html(
            entry.findtext(f"{ns}summary") or entry.findtext(f"{ns}content") or ""
        )
        pub_raw = entry.findtext(f"{ns}updated") or entry.findtext(f"{ns}published")
        items.append(
            NewsItem(
                title=title,
                url=link,
                source=default_source,
                published_at=parse_datetime_flexible(pub_raw),
                topic_id=topic_id,
                region=region,
                summary=summary[:260],
                collector=collector_name,
            )
        )

    return items


class BaseCollector(ABC):
    """所有新闻/数据采集器的抽象基类。"""

    name: str = "base"

    def __init__(self, config: AppConfig) -> None:
        self.config = config
        self.session = self._build_session()

    def _build_session(self) -> requests.Session:
        session = requests.Session()
        session.headers.update(
            {
                "User-Agent": self.config.user_agent,
                "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
            }
        )
        if self.config.proxy:
            session.proxies.update(
                {"http": self.config.proxy, "https": self.config.proxy}
            )
        return session

    def is_recent(self, item: NewsItem) -> bool:
        """判断新闻是否在配置的时间窗口内。"""
        cutoff = datetime.now() - timedelta(days=self.config.days_back)
        return item.published_at >= cutoff

    def filter_recent(self, items: Iterable[NewsItem]) -> list[NewsItem]:
        return [item for item in items if self.is_recent(item)]

    @abstractmethod
    def fetch(self, topics: list[TopicConfig]) -> tuple[list[NewsItem], list[str]]:
        """抓取指定主题列表的新闻，返回 (新闻列表, 非致命错误列表)。"""
