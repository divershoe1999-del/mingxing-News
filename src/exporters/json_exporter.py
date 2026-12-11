"""JSON 数据快照导出器（供网页看板 API 与外部扩展消费）。"""

from __future__ import annotations

import json
from pathlib import Path

from src.exporters.base import BaseExporter, EXPORTER_REGISTRY
from src.models import BriefingReport


@EXPORTER_REGISTRY.register("json")
class JsonExporter(BaseExporter):
    """将早读数据导出为结构化 JSON（默认覆盖上一日快照）。"""

    name = "json"

    def export(self, report: BriefingReport) -> Path:
        out_dir = self.resolve_output_dir()
        date_str = report.generated_at.strftime("%Y-%m-%d")
        filename = "latest.json" if self.config.overwrite_previous else f"{date_str}_早读.json"
        out_path = out_dir / filename

        payload = {
            "generated_at": report.generated_at.strftime("%Y-%m-%d %H:%M:%S"),
            "days_back": report.days_back,
            "total_news_count": report.total_news_count,
            "digests": [
                {
                    "topic": {
                        "id": d.topic.id,
                        "name": d.topic.name,
                        "category": d.topic.category,
                        "icon": d.topic.icon,
                        "beginner_intro": d.topic.beginner_intro,
                        "key_indicators": d.topic.key_indicators,
                    },
                    "domestic_items": [
                        {
                            "title": item.title,
                            "url": item.url,
                            "source": item.source,
                            "published_at": item.published_str,
                            "summary": item.summary,
                            "matched_terms": [
                                {"term": t.term, "explanation": t.explanation}
                                for t in item.matched_terms
                            ],
                        }
                        for item in d.domestic_items
                    ],
                    "international_items": [
                        {
                            "title": item.title,
                            "url": item.url,
                            "source": item.source,
                            "published_at": item.published_str,
                            "summary": item.summary,
                            "matched_terms": [
                                {"term": t.term, "explanation": t.explanation}
                                for t in item.matched_terms
                            ],
                        }
                        for item in d.international_items
                    ],
                }
                for d in report.digests
            ],
            "errors": report.errors,
        }
        out_path.write_text(
            json.dumps(payload, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        return out_path
