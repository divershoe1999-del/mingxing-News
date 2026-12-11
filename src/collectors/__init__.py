"""采集器包初始化：导入内置采集器以完成自动注册。"""

from src.collectors.base import BaseCollector, COLLECTOR_REGISTRY
from src.collectors.cn_finance_feed import CnFinanceFeedCollector
from src.collectors.rss_collector import BingRssCollector, GoogleRssCollector

__all__ = [
    "BaseCollector",
    "COLLECTOR_REGISTRY",
    "BingRssCollector",
    "GoogleRssCollector",
    "CnFinanceFeedCollector",
]
