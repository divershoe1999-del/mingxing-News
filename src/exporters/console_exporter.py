"""控制台摘要导出器。"""

from __future__ import annotations

from pathlib import Path

from src.exporters.base import BaseExporter, EXPORTER_REGISTRY
from src.models import BriefingReport


@EXPORTER_REGISTRY.register("console")
class ConsoleExporter(BaseExporter):
    """在终端输出简明早读概览。"""

    name = "console"

    def export(self, report: BriefingReport) -> Path | None:
        date_str = report.generated_at.strftime("%Y-%m-%d %H:%M")
        print("=" * 64)
        print(f"📰 {self.config.app_name} | 生成时间: {date_str}")
        print(f"📌 共收集 {report.total_news_count} 条资讯（近 {report.days_back} 天）")
        print("=" * 64)

        for digest in report.digests:
            t = digest.topic
            print(
                f"\n{t.icon} {t.name} "
                f"[国内 {len(digest.domestic_items)} 条 | 国际 {len(digest.international_items)} 条]"
            )
            if self.config.beginner_mode and t.beginner_intro:
                print(f"   💡 导读: {t.beginner_intro}")

            for label, items in (
                ("国内", digest.domestic_items),
                ("国际", digest.international_items),
            ):
                for item in items[:3]:
                    print(f"   [{label}] {item.title} ({item.source} · {item.published_str})")

        if report.errors:
            print(f"\n⚠️ 有 {len(report.errors)} 条数据源请求告警（详情见生成报告底部）")
        print("\n" + "=" * 64)
        return None
