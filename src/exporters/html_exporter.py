"""HTML 格式早读报告导出器（生成单文件网页，浏览器直接打开即可阅读）。"""

from __future__ import annotations

from pathlib import Path
import webbrowser

from jinja2 import Environment, FileSystemLoader, select_autoescape

from src.exporters.base import BaseExporter, EXPORTER_REGISTRY
from src.models import BriefingReport


@EXPORTER_REGISTRY.register("html")
class HtmlExporter(BaseExporter):
    """使用 Jinja2 模板渲染美观的交互式早读网页看板。"""

    name = "html"

    def export(self, report: BriefingReport) -> Path:
        out_dir = self.resolve_output_dir()
        date_str = report.generated_at.strftime("%Y-%m-%d")
        filename = "index.html" if self.config.overwrite_previous else f"{date_str}_早读.html"
        out_path = out_dir / filename

        templates_dir = self.project_root / "templates"
        env = Environment(
            loader=FileSystemLoader(str(templates_dir)),
            autoescape=select_autoescape(["html", "xml"]),
        )
        template = env.get_template("report.html.j2")
        html_content = template.render(
            config=self.config,
            report=report,
            date_str=date_str,
            dashboard_stats=_build_dashboard_stats(report),
        )
        out_path.write_text(html_content, encoding="utf-8")

        if self.config.auto_open_html:
            webbrowser.open(out_path.resolve().as_uri())

        return out_path


def _build_dashboard_stats(report: BriefingReport) -> dict:
    """汇总网页看板顶部 KPI 卡片所需的统计指标。"""
    domestic_total = sum(len(d.domestic_items) for d in report.digests)
    international_total = sum(len(d.international_items) for d in report.digests)
    sector_digests = [d for d in report.digests if d.topic.category == "sector"]
    macro_digests = [d for d in report.digests if d.topic.category == "macro"]

    term_counts: dict[str, tuple[str, int]] = {}
    all_glossary: dict[str, str] = {}
    for digest in report.digests:
        for item in digest.all_items:
            for term in item.matched_terms:
                all_glossary[term.term] = term.explanation
                prev = term_counts.get(term.term, (term.explanation, 0))
                term_counts[term.term] = (term.explanation, prev[1] + 1)

    top_terms = sorted(
        (
            {"term": name, "explanation": exp, "count": cnt}
            for name, (exp, cnt) in term_counts.items()
        ),
        key=lambda x: x["count"],
        reverse=True,
    )[:5]

    total = max(1, report.total_news_count)
    return {
        "domestic_total": domestic_total,
        "international_total": international_total,
        "domestic_pct": round(domestic_total * 100 / total),
        "international_pct": round(international_total * 100 / total),
        "sector_count": sum(d.total_count for d in sector_digests),
        "macro_count": sum(d.total_count for d in macro_digests),
        "top_terms": top_terms,
        "all_glossary": [
            {"term": k, "explanation": v} for k, v in all_glossary.items()
        ],
    }
