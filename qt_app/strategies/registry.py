"""策略注册中心。"""

from __future__ import annotations

from typing import Type

from .base import Strategy, StrategyMeta


class StrategyRegistry:
    def __init__(self) -> None:
        self._map: dict[str, Type[Strategy]] = {}

    def register(self, cls: Type[Strategy]) -> Type[Strategy]:
        self._map[cls.meta.id] = cls
        return cls

    def get(self, strategy_id: str) -> Type[Strategy]:
        if strategy_id not in self._map:
            raise KeyError(f"未知策略: {strategy_id}")
        return self._map[strategy_id]

    def create(self, strategy_id: str, **params) -> Strategy:
        return self.get(strategy_id)(**params)

    def list_metas(self) -> list[StrategyMeta]:
        return [cls.meta for cls in self._map.values()]

    def all_ids(self) -> list[str]:
        return list(self._map.keys())


_REGISTRY = StrategyRegistry()


def get_registry() -> StrategyRegistry:
    return _REGISTRY
