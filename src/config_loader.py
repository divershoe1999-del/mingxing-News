"""加载并解析 YAML 配置文件。"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml

from src.models import GlossaryTerm, TopicConfig


@dataclass
class AppConfig:
    """全局运行配置。"""

    app_name: str = "金融行业新闻早读"
    subtitle: str = "大宗商品与宏观数据早报"
    beginner_mode: bool = True
    days_back: int = 3
    max_items_per_topic: int = 8
    max_per_region: int = 5
    timeout_seconds: int = 12
    user_agent: str = "Mozilla/5.0"
    proxy: str = ""
    enabled_collectors: list[str] = field(default_factory=list)
    enabled_processors: list[str] = field(default_factory=list)
    enabled_exporters: list[str] = field(default_factory=list)
    output_dir: str = "output"
    overwrite_previous: bool = True
    auto_open_html: bool = False


def _read_yaml(path: Path) -> dict[str, Any]:
    if not path.exists():
        raise FileNotFoundError(f"配置文件不存在: {path}")
    with path.open("r", encoding="utf-8") as f:
        data = yaml.safe_load(f) or {}
    if not isinstance(data, dict):
        raise ValueError(f"配置文件格式错误（应为字典）: {path}")
    return data


def load_settings(config_dir: Path) -> AppConfig:
    """加载 settings.yaml。"""
    raw = _read_yaml(config_dir / "settings.yaml")
    app = raw.get("app", {})
    fetch = raw.get("fetch", {})
    collectors = raw.get("collectors", {})
    processors = raw.get("processors", {})
    exporters = raw.get("exporters", {})

    return AppConfig(
        app_name=app.get("name", "金融行业新闻早读"),
        subtitle=app.get("subtitle", ""),
        beginner_mode=bool(app.get("beginner_mode", True)),
        days_back=int(fetch.get("days_back", 3)),
        max_items_per_topic=int(fetch.get("max_items_per_topic", 8)),
        max_per_region=int(fetch.get("max_per_region", 5)),
        timeout_seconds=int(fetch.get("timeout_seconds", 12)),
        user_agent=str(fetch.get("user_agent", "Mozilla/5.0")),
        proxy=str(fetch.get("proxy", "") or ""),
        enabled_collectors=list(collectors.get("enabled", [])),
        enabled_processors=list(processors.get("enabled", [])),
        enabled_exporters=list(exporters.get("enabled", [])),
        output_dir=str(exporters.get("output_dir", "output")),
        overwrite_previous=bool(exporters.get("overwrite_previous", True)),
        auto_open_html=bool(exporters.get("auto_open_html", False)),
    )


def load_topics(config_dir: Path, selected_ids: list[str] | None = None) -> list[TopicConfig]:
    """加载 topics.yaml，并支持按主题 ID 过滤。"""
    raw = _read_yaml(config_dir / "topics.yaml")
    topics_raw = raw.get("topics", [])
    topics: list[TopicConfig] = []

    for item in topics_raw:
        topic = TopicConfig(
            id=item["id"],
            name=item["name"],
            category=item.get("category", "sector"),
            icon=item.get("icon", "📰"),
            beginner_intro=item.get("beginner_intro", ""),
            key_indicators=list(item.get("key_indicators", [])),
            queries=dict(item.get("queries", {})),
            match_keywords=list(item.get("match_keywords", [])),
        )
        if not selected_ids or topic.id in selected_ids:
            topics.append(topic)

    return topics


def load_glossary(config_dir: Path) -> list[GlossaryTerm]:
    """加载 glossary.yaml。"""
    raw = _read_yaml(config_dir / "glossary.yaml")
    terms_raw = raw.get("terms", [])
    return [
        GlossaryTerm(
            term=item["term"],
            aliases=list(item.get("aliases", [])),
            explanation=item["explanation"],
        )
        for item in terms_raw
    ]
