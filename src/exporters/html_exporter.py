"""HTML 格式早读报告导出器（生成单文件网页，浏览器直接打开即可阅读）。"""

from __future__ import annotations

from pathlib import Path
import webbrowser

from jinja2 import Environment, FileSystemLoader, select_autoescape

from src.exporters.base import BaseExporter, EXPORTER_REGISTRY
from src.models import BriefingReport


@EXPORTER_REGISTRY.register("html")
class HtmlExporter(BaseExporter):
    """使用 Jinja2 模板渲染美观的交互式早读 HTML 页面。"""

    name = "html"

    def export(self, report: BriefingReport) -> Path:
        out_dir = self.project_root / self.config.output_dir
        out_dir.mkdir(parents=True, exist_ok=True)
        date_str = report.generated_at.strftime("%Y-%m-%d")
        out_path = out_dir / f"{date_str}_早读.html"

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
        )
        out_path.write_text(html_content, encoding="utf-8")

        if self.config.auto_open_html:
            webbrowser.open(out_path.resolve().as_uri())

        return out_path
