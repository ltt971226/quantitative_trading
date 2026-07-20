"""市场态势识别：趋势 / 震荡 / 高波动，用于自动选策略。"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

import pandas as pd

from qt_app.core.indicators import TechnicalIndicators as TI


class MarketRegime(str, Enum):
    BULL_TREND = "bull_trend"  # 上升趋势
    BEAR_TREND = "bear_trend"  # 下降趋势
    RANGE = "range"  # 震荡
    HIGH_VOL = "high_vol"  # 高波动
    UNKNOWN = "unknown"

    @property
    def label_zh(self) -> str:
        return {
            MarketRegime.BULL_TREND: "上升趋势",
            MarketRegime.BEAR_TREND: "下降趋势",
            MarketRegime.RANGE: "震荡市",
            MarketRegime.HIGH_VOL: "高波动",
            MarketRegime.UNKNOWN: "未知",
        }[self]


@dataclass
class RegimeResult:
    regime: MarketRegime
    confidence: float
    adx: float
    volatility: float
    trend_slope: float
    detail: str


class RegimeDetector:
    """基于 ADX + 波动率 + 均线斜率的简单稳健分类器。"""

    def detect(self, df: pd.DataFrame) -> RegimeResult:
        if df is None or len(df) < 60:
            return RegimeResult(
                MarketRegime.UNKNOWN, 0.0, 0.0, 0.0, 0.0, "样本不足"
            )

        close = df["close"]
        high = df["high"]
        low = df["low"]

        adx = float(TI.adx(high, low, close).iloc[-1] or 0)
        vol = float(TI.volatility(close, 20).iloc[-1] or 0)
        sma20 = TI.sma(close, 20)
        sma60 = TI.sma(close, 60)
        slope = float(
            (sma20.iloc[-1] - sma20.iloc[-20]) / sma20.iloc[-20]
            if sma20.iloc[-20]
            else 0
        )
        above = float(close.iloc[-1]) > float(sma60.iloc[-1] or close.iloc[-1])

        # 高波动优先
        if vol > 0.35:
            return RegimeResult(
                MarketRegime.HIGH_VOL,
                min(0.95, 0.5 + vol),
                adx,
                vol,
                slope,
                f"20日年化波动率 {vol:.1%} 偏高，偏向防御/网格",
            )

        if adx >= 25:
            if slope > 0 and above:
                return RegimeResult(
                    MarketRegime.BULL_TREND,
                    min(0.95, adx / 50),
                    adx,
                    vol,
                    slope,
                    f"ADX={adx:.1f} 且均线上行，趋势多头策略更优",
                )
            if slope < 0 and not above:
                return RegimeResult(
                    MarketRegime.BEAR_TREND,
                    min(0.95, adx / 50),
                    adx,
                    vol,
                    slope,
                    f"ADX={adx:.1f} 且均线下行，空头/避险策略更优",
                )

        return RegimeResult(
            MarketRegime.RANGE,
            min(0.9, (25 - adx) / 25 + 0.4) if adx < 25 else 0.5,
            adx,
            vol,
            slope,
            f"ADX={adx:.1f} 趋势不强，均值回归/震荡策略更优",
        )
