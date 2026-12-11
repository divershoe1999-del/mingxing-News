"""金融行业新闻早读 CLI 一键入口。"""

from __future__ import annotations

import argparse
from pathlib import Path
import sys

from src.collectors import COLLECTOR_REGISTRY
from src.config_loader import load_topics
from src.exporters import EXPORTER_REGISTRY
from src.pipeline import run_pipeline
from src.processors import PROCESSOR_REGISTRY


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="金融行业新闻早读（煤·电·铝·硅·化肥 + 国内外宏观数据）"
    )
    parser.add_argument(
        "--topics",
        nargs="+",
        help="只抓取指定主题 ID，例如: --topics coal power macro_cn",
    )
    parser.add_argument(
        "--days",
        type=int,
        help="抓取最近几天的资讯（覆盖 settings.yaml 中的 days_back）",
    )
    parser.add_argument(
        "--formats",
        nargs="+",
        choices=EXPORTER_REGISTRY.list_names(),
        help="指定导出格式，例如: --formats markdown html console",
    )
    parser.add_argument(
        "--open",
        action="store_true",
        help="生成后自动用浏览器打开 HTML 早读页面",
    )
    parser.add_argument(
        "--list-modules",
        action="store_true",
        help="列出当前已配置的主题与已注册的可扩展模块",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    project_root = Path(__file__).resolve().parent

    if args.list_modules:
        topics = load_topics(project_root / "config")
        print("📋 已配置主题:")
        for t in topics:
            print(f"  - {t.id:14s} | {t.icon} {t.name} ({t.category})")
        print("🔌 已注册采集器:", ", ".join(COLLECTOR_REGISTRY.list_names()))
        print("⚙️  已注册处理器:", ", ".join(PROCESSOR_REGISTRY.list_names()))
        print("📤 已注册导出器:", ", ".join(EXPORTER_REGISTRY.list_names()))
        return 0

    _, files = run_pipeline(
        project_root=project_root,
        selected_topics=args.topics,
        days_override=args.days,
        formats_override=args.formats,
        auto_open_override=True if args.open else None,
    )

    if files:
        print("\n✅ 报告已生成:")
        for f in files:
            print(f"   - {f}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
