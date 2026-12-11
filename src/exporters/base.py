"""导出层基类与注册表。"""

from __future__ import annotations

from abc import ABC, abstractmethod
from pathlib import Path

from src.config_loader import AppConfig
from src.models import BriefingReport
from src.registry import ModuleRegistry

EXPORTER_REGISTRY: ModuleRegistry["BaseExporter"] = ModuleRegistry("导出器")


class BaseExporter(ABC):
    """报告导出器基类（Markdown、HTML、控制台、微信/邮件推送等）。"""

    name: str = "base"

    def __init__(self, config: AppConfig, project_root: Path) -> None:
        self.config = config
        self.project_root = project_root

    @abstractmethod
    def export(self, report: BriefingReport) -> Path | None:
        """导出早读报告，若生成了文件则返回文件路径。"""
