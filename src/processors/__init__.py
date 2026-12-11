"""处理器包初始化：导入内置处理器以完成自动注册。"""

from src.processors.base import BaseProcessor, PROCESSOR_REGISTRY, ProcessorContext
from src.processors.beginner_helper import BeginnerHelperProcessor
from src.processors.classifier import ClassifierProcessor
from src.processors.dedup import DedupProcessor

__all__ = [
    "BaseProcessor",
    "PROCESSOR_REGISTRY",
    "ProcessorContext",
    "DedupProcessor",
    "ClassifierProcessor",
    "BeginnerHelperProcessor",
]
