"""可扩展模块注册中心：新增采集器、处理器或导出器只需注册即可。"""

from __future__ import annotations

from typing import Callable, Generic, TypeVar

T = TypeVar("T")


class ModuleRegistry(Generic[T]):
    """轻量级插件注册表。"""

    def __init__(self, kind: str) -> None:
        self.kind = kind
        self._items: dict[str, type[T]] = {}

    def register(self, name: str) -> Callable[[type[T]], type[T]]:
        """装饰器：将类按名称注册到对应模块层。"""

        def decorator(cls: type[T]) -> type[T]:
            self._items[name] = cls
            return cls

        return decorator

    def get(self, name: str) -> type[T]:
        if name not in self._items:
            available = ", ".join(sorted(self._items)) or "无"
            raise KeyError(f"未找到{self.kind}模块 '{name}'，已注册模块: {available}")
        return self._items[name]

    def list_names(self) -> list[str]:
        return sorted(self._items.keys())
