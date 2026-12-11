"""Markdown 格式早读报告导出器。"""

from __future__ import annotations

from pathlib import Path

from src.exporters.base import BaseExporter, EXPORTER_REGISTRY
from src.models import BriefingReport, NewsItem


def _format_news_md(idx: int, item: NewsItem) -> list[str]:
    lines = [
        f"{idx}. **[{item.title}]({item.url})**",
        f"   - 来源：{item.source} ｜ 时间：{item.published_str}",
    ]
    if item.summary:
        lines.append(f"   - 摘要：{item.summary}")
    if item.matched_terms:
        terms_str = "、".join(t.term for t in item.matched_terms)
        lines.append(f"   - 涉及术语：{terms_str}")
    return lines


@EXPORTER_REGISTRY.register("markdown")
class MarkdownExporter(BaseExporter):
    """将每日早读导出为 Markdown 文档，方便在编辑器或笔记软件阅读。"""

    name = "markdown"

    def export(self, report: BriefingReport) -> Path:
        out_dir = self.resolve_output_dir()
        date_str = report.generated_at.strftime("%Y-%m-%d")
        filename = "latest.md" if self.config.overwrite_previous else f"{date_str}_早读.md"
        out_path = out_dir / filename

        lines: list[str] = [
            f"# {self.config.app_name}（{date_str}）",
            "",
            f"> {self.config.subtitle} ｜ 统计范围：近 {report.days_back} 天 ｜ 共 {report.total_news_count} 条资讯",
            "",
        ]

        for digest in report.digests:
            t = digest.topic
            lines.append(f"## {t.icon} {t.name}")
            lines.append("")
            if self.config.beginner_mode and t.beginner_intro:
                lines.append(f"> 💡 **初学者导读**：{t.beginner_intro}")
                if t.key_indicators:
                    lines.append(f"> 📊 **核心关注指标**：{' / '.join(t.key_indicators)}")
                lines.append("")

            lines.append("### 🇨🇳 国内动态")
            if digest.domestic_items:
                for i, item in enumerate(digest.domestic_items, start=1):
                    lines.extend(_format_news_md(i, item))
            else:
                lines.append("- 暂无符合条件的最新国内资讯")
            lines.append("")

            lines.append("### 🌍 国际动态")
            if digest.international_items:
                for i, item in enumerate(digest.international_items, start=1):
                    lines.extend(_format_news_md(i, item))
            else:
                lines.append("- 暂无符合条件的最新国际资讯")
            lines.append("")

            if self.config.beginner_mode and digest.glossary_notes:
                lines.append("### 📖 本板块术语小贴士")
                for term in digest.glossary_notes:
                    lines.append(f"- **{term.term}**：{term.explanation}")
                lines.append("")

        if report.errors:
            lines.append("## ⚠️ 采集告警（部分数据源未返回）")
            for err in report.errors:
                lines.append(f"- {err}")
            lines.append("")

        out_path.write_text("\n".join(lines), encoding="utf-8")
        return out_path
