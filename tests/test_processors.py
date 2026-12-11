"""处理器管道单元测试：去重、相关性过滤、金融术语匹配。"""

from __future__ import annotations

from datetime import datetime, timedelta
from pathlib import Path
import unittest

from src.config_loader import load_glossary, load_settings, load_topics
from src.models import NewsItem
from src.processors import (
    BeginnerHelperProcessor,
    ClassifierProcessor,
    DedupProcessor,
    ProcessorContext,
)

CONFIG_DIR = Path(__file__).resolve().parent.parent / "config"


class ProcessorTests(unittest.TestCase):
    def setUp(self) -> None:
        self.config = load_settings(CONFIG_DIR)
        topics_list = load_topics(CONFIG_DIR)
        self.context = ProcessorContext(
            config=self.config,
            topics={t.id: t for t in topics_list},
            glossary=load_glossary(CONFIG_DIR),
        )

    def test_dedup_removes_duplicate_urls_and_similar_titles(self) -> None:
        now = datetime.now()
        items = [
            NewsItem(
                title="中国制造业PMI回升至荣枯线上方 - 证券时报",
                url="https://example.com/1?from=a",
                source="证券时报",
                published_at=now,
                topic_id="macro_cn",
                region="domestic",
                summary="完整摘要内容",
            ),
            NewsItem(
                title="中国制造业PMI回升至荣枯线上方",
                url="https://example.com/2",
                source="财经网",
                published_at=now - timedelta(hours=1),
                topic_id="macro_cn",
                region="domestic",
            ),
        ]
        result = DedupProcessor().process(items, self.context)
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0].source, "证券时报")

    def test_classifier_filters_irrelevant_and_sorts_by_score(self) -> None:
        now = datetime.now()
        items = [
            NewsItem(
                title="某明星演唱会昨晚举行",
                url="https://example.com/noise",
                source="娱乐",
                published_at=now,
                topic_id="aluminum",
                region="domestic",
            ),
            NewsItem(
                title="电解铝与氧化铝价格双双上涨",
                url="https://example.com/alu",
                source="金属网",
                published_at=now - timedelta(hours=2),
                topic_id="aluminum",
                region="domestic",
                summary="LME铝库存持续去库",
            ),
        ]
        result = ClassifierProcessor().process(items, self.context)
        self.assertEqual(len(result), 1)
        self.assertIn("电解铝", result[0].title)
        self.assertGreater(result[0].score, 0)

    def test_beginner_helper_matches_glossary_terms(self) -> None:
        item = NewsItem(
            title="央行下调LPR并关注CPI与PPI走势",
            url="https://example.com/macro",
            source="央行网站",
            published_at=datetime.now(),
            topic_id="macro_cn",
            region="domestic",
        )
        result = BeginnerHelperProcessor().process([item], self.context)
        matched_names = {t.term for t in result[0].matched_terms}
        self.assertIn("LPR", matched_names)
        self.assertIn("CPI", matched_names)
        self.assertIn("PPI", matched_names)


if __name__ == "__main__":
    unittest.main()
