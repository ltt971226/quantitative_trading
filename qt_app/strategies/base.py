"""策略抽象基类。"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from enum import IntEnum
from typing import Any

import pandas as pd

from qt_app.data.market_regime import MarketRegime


class Signal(IntEnum):
    SELL = -1
    HOLD = 0
    BUY = 1


@dataclass
class StrategyMeta:
    id: str
    name: str
    category: str
    description: str
    suited_regimes: list[MarketRegime] = field(default_factory=list)
    params: dict[str, Any] = field(default_factory=dict)


class Strategy(ABC):
    meta: StrategyMeta

    def __init__(self, **params: Any) -> None:
        self.params = {**self.meta.params, **params}

    @abstractmethod
    def generate_signals(self, df: pd.DataFrame) -> pd.Series:
        """返回与 df 等长的 Signal 序列（-1/0/1）。"""

    def prepare(self, df: pd.DataFrame) -> pd.DataFrame:
        """可选：附加指标列。"""
        return df.copy()
