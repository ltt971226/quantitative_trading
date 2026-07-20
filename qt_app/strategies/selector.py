"""根据市场态势自动推荐 / 选择策略。"""

from __future__ import annotations

from dataclasses import dataclass

import pandas as pd

from qt_app.data.market_regime import MarketRegime, RegimeDetector, RegimeResult

from .base import Strategy
from .registry import get_registry


@dataclass
class SelectionResult:
    regime: RegimeResult
    recommended_ids: list[str]
    primary_id: str
    reason: str


# 态势 -> 优先策略顺序
REGIME_STRATEGY_MAP: dict[MarketRegime, list[str]] = {
    MarketRegime.BULL_TREND: [
        "dual_ma",
        "macd_trend",
        "breakout",
        "momentum",
        "turtle",
    ],
    MarketRegime.BEAR_TREND: [
        "dual_ma",
        "macd_trend",
        "atr_stop",
        "rsi_mean_reversion",
    ],
    MarketRegime.RANGE: [
        "bollinger_reversion",
        "rsi_mean_reversion",
        "kdj_oscillator",
        "grid_like",
        "mean_reversion_zscore",
    ],
    MarketRegime.HIGH_VOL: [
        "atr_stop",
        "grid_like",
        "bollinger_reversion",
        "volatility_breakout",
    ],
    MarketRegime.UNKNOWN: [
        "dual_ma",
        "macd_trend",
        "rsi_mean_reversion",
    ],
}


class StrategySelector:
    def __init__(self) -> None:
        self.detector = RegimeDetector()
        self.registry = get_registry()

    def select(self, df: pd.DataFrame, top_n: int = 3) -> SelectionResult:
        regime = self.detector.detect(df)
        candidates = REGIME_STRATEGY_MAP.get(regime.regime, REGIME_STRATEGY_MAP[MarketRegime.UNKNOWN])
        available = [sid for sid in candidates if sid in self.registry.all_ids()]
        # 补充注册表中声明适配该态势的策略
        for meta in self.registry.list_metas():
            if regime.regime in meta.suited_regimes and meta.id not in available:
                available.append(meta.id)
        chosen = available[:top_n] or self.registry.all_ids()[:top_n]
        primary = chosen[0] if chosen else "dual_ma"
        reason = (
            f"当前判定为【{regime.regime.label_zh}】（置信度 {regime.confidence:.0%}）。"
            f"{regime.detail}。推荐优先使用：{primary}。"
        )
        return SelectionResult(regime, chosen, primary, reason)

    def create_primary(self, df: pd.DataFrame, **params) -> tuple[Strategy, SelectionResult]:
        result = self.select(df)
        strategy = self.registry.create(result.primary_id, **params)
        return strategy, result
