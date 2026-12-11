"""端到端流水线、每日覆盖机制、看板导出与本地 HTTP 服务测试。"""

from __future__ import annotations

from datetime import datetime
import io
import json
from pathlib import Path
import shutil
import tempfile
import unittest

import yaml

from src.collectors.base import BaseCollector, COLLECTOR_REGISTRY
from src.config_loader import load_settings
from src.models import NewsItem, TopicConfig
from src.pipeline import run_pipeline
from src.web_server import create_dashboard_handler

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
    def test_pipeline_overwrites_previous_day_and_generates_dashboard(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_root = Path(tmp)
            shutil.copytree(PROJECT_ROOT / "config", tmp_root / "config")
            shutil.copytree(PROJECT_ROOT / "templates", tmp_root / "templates")

            out_dir = tmp_root / "output"
            out_dir.mkdir(parents=True, exist_ok=True)
            (out_dir / ".gitkeep").write_text("", encoding="utf-8")
            old_html = out_dir / "2026-12-10_早读.html"
            old_md = out_dir / "2026-12-10_早读.md"
            old_html.write_text("old day html", encoding="utf-8")
            old_md.write_text("old day md", encoding="utf-8")

            cfg = load_settings(tmp_root / "config")
            cfg.enabled_collectors = ["_mock_test_collector"]
            cfg.enabled_exporters = ["markdown", "html", "json"]
            cfg.overwrite_previous = True
            cfg.auto_open_html = False

            report, files = run_pipeline(
                project_root=tmp_root,
                selected_topics=["coal", "macro_global"],
                config_override=cfg,
            )

            self.assertEqual(report.total_news_count, 3)
            self.assertEqual(len(files), 3)
            # 上一日文件应被清除，仅保留最新快照与 .gitkeep
            self.assertFalse(old_html.exists())
            self.assertFalse(old_md.exists())
            self.assertTrue((out_dir / ".gitkeep").exists())
            self.assertTrue((out_dir / "index.html").exists())
            self.assertTrue((out_dir / "latest.md").exists())
            self.assertTrue((out_dir / "latest.json").exists())

            md_text = (out_dir / "latest.md").read_text(encoding="utf-8")
            html_text = (out_dir / "index.html").read_text(encoding="utf-8")
            json_data = json.loads((out_dir / "latest.json").read_text(encoding="utf-8"))

            self.assertIn("煤炭 (Coal)", md_text)
            self.assertIn("今日资讯总量", html_text)
            self.assertIn("每日覆盖旧数据", html_text)
            self.assertIn("美联储 / FOMC", html_text)
            self.assertEqual(json_data["total_news_count"], 3)

    def test_dashboard_http_server_routes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_root = Path(tmp)
            shutil.copytree(PROJECT_ROOT / "config", tmp_root / "config")
            shutil.copytree(PROJECT_ROOT / "templates", tmp_root / "templates")
            # 替换临时目录 settings.yaml 中采集器为 mock，避免测试外网请求
            settings_path = tmp_root / "config" / "settings.yaml"
            settings_data = yaml.safe_load(settings_path.read_text(encoding="utf-8"))
            settings_data["collectors"]["enabled"] = ["_mock_test_collector"]
            settings_data["exporters"]["enabled"] = ["markdown", "html", "json"]
            settings_path.write_text(
                yaml.safe_dump(settings_data, allow_unicode=True),
                encoding="utf-8",
            )

            handler_cls = create_dashboard_handler(
                project_root=tmp_root,
                selected_topics=["coal", "macro_global"],
            )

            def invoke(raw_request: bytes) -> tuple[int, str]:
                class _FakeSocket:
                    def __init__(self, data: bytes) -> None:
                        self._rfile = io.BytesIO(data)
                        self._wfile = io.BytesIO()

                    def makefile(self, mode: str, *args: object, **kwargs: object):
                        return self._rfile if "r" in mode else self._wfile

                    def sendall(self, data: bytes) -> None:
                        self._wfile.write(data)

                    def close(self) -> None:
                        pass

                sock = _FakeSocket(raw_request)
                handler_cls(sock, ("127.0.0.1", 0), None)
                raw_resp = sock._wfile.getvalue().decode("utf-8")
                head, _, body = raw_resp.partition("\r\n\r\n")
                status_code = int(head.splitlines()[0].split()[1])
                return status_code, body

            status_html, body_html = invoke(b"GET / HTTP/1.1\r\nHost: localhost\r\n\r\n")
            self.assertEqual(status_html, 200)
            self.assertIn("每日看板", body_html)

            status_json, body_json = invoke(b"GET /api/latest HTTP/1.1\r\nHost: localhost\r\n\r\n")
            self.assertEqual(status_json, 200)
            self.assertEqual(json.loads(body_json)["total_news_count"], 3)

            status_refresh, body_refresh = invoke(
                b"POST /api/refresh HTTP/1.1\r\nHost: localhost\r\nContent-Length: 0\r\n\r\n"
            )
            self.assertEqual(status_refresh, 200)
            self.assertTrue(json.loads(body_refresh)["ok"])


if __name__ == "__main__":
    unittest.main()
