"""国内财经快讯/公开资讯采集器（面向国内市场与宏观数据快讯）。"""

from __future__ import annotations

from src.collectors.base import (
    BaseCollector,
    COLLECTOR_REGISTRY,
    clean_html,
    parse_datetime_flexible,
)
from src.models import NewsItem, TopicConfig

# 新浪财经滚动新闻公开接口（pageid=153, lid=2509 为财经要闻/宏观滚动）
SINA_ROLL_API = (
    "https://feed.mix.sina.com.cn/api/roll/get"
    "?pageid=153&lid=2509&k=&num=50&page=1"
)


@COLLECTOR_REGISTRY.register("cn_finance_feed")
class CnFinanceFeedCollector(BaseCollector):
    """抓取国内财经滚动资讯，并按主题关键词匹配到对应板块。"""

    name = "cn_finance_feed"

    def fetch(self, topics: list[TopicConfig]) -> tuple[list[NewsItem], list[str]]:
        collected: list[NewsItem] = []
        errors: list[str] = []

        try:
            resp = self.session.get(SINA_ROLL_API, timeout=self.config.timeout_seconds)
            resp.raise_for_status()
            payload = resp.json()
            rows = payload.get("result", {}).get("data", [])
        except Exception as exc:  # noqa: BLE001
            errors.append(f"[{self.name}] 获取国内财经滚动资讯失败: {exc}")
            return collected, errors

        for row in rows:
            title = clean_html(row.get("title") or "")
            url = (row.get("url") or "").strip()
            if not title or not url:
                continue

            summary = clean_html(row.get("intro") or row.get("summary") or "")
            source = (row.get("media_name") or "新浪财经").strip()
            pub_time = parse_datetime_flexible(row.get("ctime") or row.get("intime"))
            haystack = f"{title} {summary}".lower()

            for topic in topics:
                if self._matches_topic(haystack, topic):
                    item = NewsItem(
                        title=title,
                        url=url,
                        source=source,
                        published_at=pub_time,
                        topic_id=topic.id,
                        region="domestic",
                        summary=summary[:260],
                        collector=self.name,
                    )
                    if self.is_recent(item):
                        collected.append(item)

        return collected, errors

    @staticmethod
    def _matches_topic(text: str, topic: TopicConfig) -> bool:
        return any(kw.lower() in text for kw in topic.match_keywords)
