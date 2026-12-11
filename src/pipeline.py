"""早读生成流水线：编排 采集 -> 处理 -> 聚合 -> 导出。"""

from __future__ import annotations

from datetime import datetime
from pathlib import Path

from src.collectors import COLLECTOR_REGISTRY
from src.config_loader import AppConfig, load_glossary, load_settings, load_topics
from src.exporters import EXPORTER_REGISTRY, cleanup_output_dir
from src.models import BriefingReport, GlossaryTerm, NewsItem, TopicConfig, TopicDigest
from src.processors import PROCESSOR_REGISTRY, ProcessorContext


def build_digests(
    topics: list[TopicConfig],
    items: list[NewsItem],
) -> list[TopicDigest]:
    """将处理后的新闻按主题与国内外分组，并汇总术语小贴士。"""
    digests: list[TopicDigest] = []
    by_topic: dict[str, list[NewsItem]] = {t.id: [] for t in topics}
    for item in items:
        if item.topic_id in by_topic:
            by_topic[item.topic_id].append(item)

    for topic in topics:
        topic_items = by_topic[topic.id]
        domestic = [i for i in topic_items if i.region == "domestic"]
        international = [i for i in topic_items if i.region == "international"]

        seen_terms: dict[str, GlossaryTerm] = {}
        for item in topic_items:
            for term in item.matched_terms:
                seen_terms.setdefault(term.term, term)

        digests.append(
            TopicDigest(
                topic=topic,
                domestic_items=domestic,
                international_items=international,
                glossary_notes=list(seen_terms.values()),
            )
        )
    return digests


def run_pipeline(
    project_root: Path,
    selected_topics: list[str] | None = None,
    days_override: int | None = None,
    formats_override: list[str] | None = None,
    auto_open_override: bool | None = None,
    config_override: AppConfig | None = None,
) -> tuple[BriefingReport, list[Path]]:
    """执行完整的早读抓取与报告生成流程。"""
    config_dir = project_root / "config"
    config = config_override or load_settings(config_dir)
    if days_override is not None:
        config.days_back = days_override
    if formats_override is not None:
        config.enabled_exporters = formats_override
    if auto_open_override is not None:
        config.auto_open_html = auto_open_override

    topics = load_topics(config_dir, selected_ids=selected_topics)
    glossary = load_glossary(config_dir)

    raw_items: list[NewsItem] = []
    errors: list[str] = []

    for collector_name in config.enabled_collectors:
        collector_cls = COLLECTOR_REGISTRY.get(collector_name)
        collector = collector_cls(config)
        items, errs = collector.fetch(topics)
        raw_items.extend(items)
        errors.extend(errs)

    context = ProcessorContext(
        config=config,
        topics={t.id: t for t in topics},
        glossary=glossary,
    )
    processed_items = raw_items
    for processor_name in config.enabled_processors:
        processor_cls = PROCESSOR_REGISTRY.get(processor_name)
        processor = processor_cls()
        processed_items = processor.process(processed_items, context)

    digests = build_digests(topics, processed_items)
    report = BriefingReport(
        generated_at=datetime.now(),
        days_back=config.days_back,
        digests=digests,
        errors=errors,
    )

    if config.overwrite_previous:
        cleanup_output_dir(project_root / config.output_dir)

    generated_files: list[Path] = []
    for exporter_name in config.enabled_exporters:
        exporter_cls = EXPORTER_REGISTRY.get(exporter_name)
        exporter = exporter_cls(config, project_root)
        out_path = exporter.export(report)
        if out_path is not None:
            generated_files.append(out_path)

    return report, generated_files
