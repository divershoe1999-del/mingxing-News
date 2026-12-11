"""基于搜索 RSS 的新闻采集器（Bing News RSS 与 Google News RSS）。"""

from __future__ import annotations

from urllib.parse import quote_plus

from src.collectors.base import BaseCollector, COLLECTOR_REGISTRY, parse_rss_xml
from src.models import NewsItem, RegionType, TopicConfig


class _BaseSearchRssCollector(BaseCollector):
    """共享的关键词搜索型 RSS 采集逻辑。"""

    source_label: str = "RSS"

    def build_url(self, query: str, region: RegionType) -> str:
        raise NotImplementedError

    def fetch(self, topics: list[TopicConfig]) -> tuple[list[NewsItem], list[str]]:
        collected: list[NewsItem] = []
        errors: list[str] = []

        for topic in topics:
            for region in ("domestic", "international"):
                queries = topic.queries.get(region, [])
                for query in queries:
                    url = self.build_url(query, region)
                    try:
                        resp = self.session.get(url, timeout=self.config.timeout_seconds)
                        resp.raise_for_status()
                        items = parse_rss_xml(
                            resp.text,
                            topic_id=topic.id,
                            region=region,
                            collector_name=self.name,
                            default_source=self.source_label,
                        )
                        collected.extend(self.filter_recent(items))
                    except Exception as exc:  # noqa: BLE001
                        errors.append(
                            f"[{self.name}] {topic.id}/{region} 查询 '{query}' 失败: {exc}"
                        )

        return collected, errors


@COLLECTOR_REGISTRY.register("bing_rss")
class BingRssCollector(_BaseSearchRssCollector):
    """Bing 新闻搜索 RSS 采集器（中英文均可稳定抓取）。"""

    name = "bing_rss"
    source_label = "Bing News"

    def build_url(self, query: str, region: RegionType) -> str:
        encoded = quote_plus(query)
        mkt = "zh-CN" if region == "domestic" else "en-US"
        setlang = "zh-Hans" if region == "domestic" else "en"
        return (
            f"https://www.bing.com/news/search?q={encoded}"
            f"&format=rss&mkt={mkt}&setlang={setlang}"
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
