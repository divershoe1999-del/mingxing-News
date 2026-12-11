"""导出层基类、注册表与输出目录清理工具。"""

from __future__ import annotations

from abc import ABC, abstractmethod
from pathlib import Path

from src.config_loader import AppConfig
from src.models import BriefingReport
from src.registry import ModuleRegistry

EXPORTER_REGISTRY: ModuleRegistry["BaseExporter"] = ModuleRegistry("导出器")


def cleanup_output_dir(out_dir: Path) -> None:
    """清理上一日生成的报告与数据文件，确保每日只保留最新快照。"""
    if not out_dir.exists():
        return
    for entry in out_dir.iterdir():
        if entry.is_file() and entry.name != ".gitkeep":
            entry.unlink()


class BaseExporter(ABC):
    """报告导出器基类（Markdown、HTML 看板、JSON、控制台、推送等）。"""

    name: str = "base"

    def __init__(self, config: AppConfig, project_root: Path) -> None:
        self.config = config
        self.project_root = project_root

    def resolve_output_dir(self) -> Path:
        out_dir = self.project_root / self.config.output_dir
        out_dir.mkdir(parents=True, exist_ok=True)
        return out_dir

    @abstractmethod
    def export(self, report: BriefingReport) -> Path | None:
        """导出早读报告，若生成了文件则返回文件路径。"""
