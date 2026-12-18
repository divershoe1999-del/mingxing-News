"""配置加载与采集解析逻辑测试。"""

from __future__ import annotations

from pathlib import Path
import unittest

from src.collectors.base import parse_rss_xml
from src.config_loader import load_glossary, load_settings, load_topics

PROJECT_ROOT = Path(__file__).resolve().parent.parent
CONFIG_DIR = PROJECT_ROOT / "config"


class ConfigAndParsingTests(unittest.TestCase):
    def test_load_all_topics_covers_required_sectors_and_macro(self) -> None:
        topics = load_topics(CONFIG_DIR)
        ids = {t.id for t in topics}
        expected = {
            "coal",
            "power",
            "aluminum",
            "silicon",
            "fertilizer",
            "reits",
            "macro_cn",
            "macro_global",
        }
        self.assertTrue(expected.issubset(ids))
        for t in topics:
            self.assertTrue(t.beginner_intro)
            self.assertTrue(t.match_keywords)

    def test_load_settings_and_glossary(self) -> None:
        settings = load_settings(CONFIG_DIR)
        self.assertIn("bing_rss", settings.enabled_collectors)
        self.assertIn("markdown", settings.enabled_exporters)
        glossary = load_glossary(CONFIG_DIR)
        terms = {g.term for g in glossary}
        self.assertIn("PMI", terms)
        self.assertIn("LPR", terms)

    def test_parse_rss_xml_extracts_news_items(self) -> None:
        rss_xml = """<?xml version="1.0" encoding="utf-8"?>
        <rss version="2.0" xmlns:News="http://www.bing.com/news">
          <channel>
            <item>
              <title>动力煤价格稳中有升，电厂冬储启动</title>
              <link>https://example.com/coal-1</link>
              <description>&lt;b&gt;秦皇岛&lt;/b&gt; 5500大卡煤炭市场活跃</description>
              <pubDate>Thu, 10 Dec 2026 08:00:00 GMT</pubDate>
              <News:Source>财经日报</News:Source>
            </item>
          </channel>
        </rss>"""
        items = parse_rss_xml(
            rss_xml,
            topic_id="coal",
            region="domestic",
            collector_name="bing_rss",
        )
        self.assertEqual(len(items), 1)
        self.assertEqual(items[0].source, "财经日报")
        self.assertIn("5500大卡", items[0].summary)


if __name__ == "__main__":
    unittest.main()
