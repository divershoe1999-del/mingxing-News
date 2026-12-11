"""端到端流水线与导出器测试（使用临时目录和模拟采集器）。"""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
import shutil
import tempfile
import unittest

from src.collectors.base import BaseCollector, COLLECTOR_REGISTRY
from src.config_loader import load_settings
from src.models import NewsItem, TopicConfig
from src.pipeline import run_pipeline

PROJECT_ROOT = Path(__file__).resolve().parent.parent


@COLLECTOR_REGISTRY.register("_mock_test_collector")
class _MockCollector(BaseCollector):
    name = "_mock_test_collector"

    def fetch(self, topics: list[TopicConfig]) -> tuple[list[NewsItem], list[str]]:
        now = datetime.now()
        sample = [
            NewsItem(
                title="煤炭保供稳价政策持续发力，动力煤价格平稳",
                url="https://example.com/coal-cn",
                source="模拟财经",
                published_at=now,
                topic_id="coal",
                region="domestic",
                summary="重点电厂库存处于高位。",
                collector=self.name,
            ),
            NewsItem(
                title="Global thermal coal price steadies amid Asian demand",
                url="https://example.com/coal-intl",
                source="Mock Reuters",
                published_at=now,
                topic_id="coal",
                region="international",
                summary="Australian Newcastle coal exports remain steady.",
                collector=self.name,
            ),
            NewsItem(
                title="美联储维持利率不变，市场紧盯非农与CPI数据",
                url="https://example.com/fed",
                source="模拟国际",
                published_at=now,
                topic_id="macro_global",
                region="international",
                summary="FOMC 强调通胀路径仍需观察。",
                collector=self.name,
            ),
        ]
        return sample, []


class PipelineAndExportersTests(unittest.TestCase):
    def test_pipeline_generates_markdown_and_html(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_root = Path(tmp)
            shutil.copytree(PROJECT_ROOT / "config", tmp_root / "config")
            shutil.copytree(PROJECT_ROOT / "templates", tmp_root / "templates")

            cfg = load_settings(tmp_root / "config")
            cfg.enabled_collectors = ["_mock_test_collector"]
            cfg.enabled_exporters = ["markdown", "html"]
            cfg.auto_open_html = False

            report, files = run_pipeline(
                project_root=tmp_root,
                selected_topics=["coal", "macro_global"],
                config_override=cfg,
            )

            self.assertEqual(report.total_news_count, 3)
            self.assertEqual(len(files), 2)
            md_path, html_path = files
            md_text = md_path.read_text(encoding="utf-8")
            html_text = html_path.read_text(encoding="utf-8")

            self.assertIn("煤炭 (Coal)", md_text)
            self.assertIn("初学者导读", md_text)
            self.assertIn("美联储 / FOMC", html_text)
            self.assertIn("Global thermal coal price", html_text)


if __name__ == "__main__":
    unittest.main()
