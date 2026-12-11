"""基于搜索 RSS 的新闻采集器（Bing News RSS 与 Google News RSS）。"""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor, as_completed
from urllib.parse import quote_plus

from src.collectors.base import BaseCollector, COLLECTOR_REGISTRY, parse_rss_xml
from src.models import NewsItem, RegionType, TopicConfig


class _BaseSearchRssCollector(BaseCollector):
    """共享的关键词搜索型 RSS 采集逻辑（并发抓取提升速度）。"""

    source_label: str = "RSS"
    max_workers: int = 8

    def build_url(self, query: str, region: RegionType) -> str:
        raise NotImplementedError

    def _fetch_single(
        self, topic_id: str, region: RegionType, query: str
    ) -> tuple[list[NewsItem], str | None]:
        url = self.build_url(query, region)
        try:
            resp = self.session.get(url, timeout=self.config.timeout_seconds)
            resp.raise_for_status()
            items = parse_rss_xml(
                resp.text,
                topic_id=topic_id,
                region=region,
                collector_name=self.name,
                default_source=self.source_label,
            )
            return self.filter_recent(items), None
        except Exception as exc:  # noqa: BLE001
            return [], f"[{self.name}] {topic_id}/{region} 查询 '{query}' 失败: {exc}"

    def fetch(self, topics: list[TopicConfig]) -> tuple[list[NewsItem], list[str]]:
        collected: list[NewsItem] = []
        errors: list[str] = []
        tasks: list[tuple[str, RegionType, str]] = []

        for topic in topics:
            for region in ("domestic", "international"):
                for query in topic.queries.get(region, []):
                    tasks.append((topic.id, region, query))

        if not tasks:
            return collected, errors

        with ThreadPoolExecutor(max_workers=self.max_workers) as pool:
            futures = [
                pool.submit(self._fetch_single, topic_id, region, query)
                for topic_id, region, query in tasks
            ]
            for fut in as_completed(futures):
                items, err = fut.result()
                collected.extend(items)
                if err:
                    errors.append(err)

        return collected, errors


@COLLECTOR_REGISTRY.register("bing_rss")
class BingRssCollector(_BaseSearchRssCollector):
    """Bing 新闻搜索 RSS 采集器（中英文均可稳定抓取）。"""

    name = "bing_rss"
    source_label = "Bing News"

    def build_url(self, query: str, region: RegionType) -> str:
        encoded = quote_plus(query)
        if region == "domestic":
            return f"https://www.bing.com/news/search?q={encoded}&format=rss"
        return (
            f"https://www.bing.com/news/search?q={encoded}"
            "&format=rss&mkt=en-US&setlang=en"
        )


@COLLECTOR_REGISTRY.register("google_rss")
class GoogleRssCollector(_BaseSearchRssCollector):
    """Google News 搜索 RSS 采集器（国际主流媒体覆盖广）。"""

    name = "google_rss"
    source_label = "Google News"

    def build_url(self, query: str, region: RegionType) -> str:
        encoded = quote_plus(query)
        if region == "domestic":
            return (
                f"https://news.google.com/rss/search?q={encoded}"
                "&hl=zh-CN&gl=CN&ceid=CN:zh-Hans"
            )
        return (
            f"https://news.google.com/rss/search?q={encoded}"
            "&hl=en-US&gl=US&ceid=US:en"
        )
