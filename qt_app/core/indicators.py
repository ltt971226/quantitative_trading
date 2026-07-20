"""常用技术指标，供策略与数据挖掘复用。"""

from __future__ import annotations

import numpy as np
import pandas as pd


class TechnicalIndicators:
    @staticmethod
    def sma(series: pd.Series, window: int) -> pd.Series:
        return series.rolling(window, min_periods=window).mean()

    @staticmethod
    def ema(series: pd.Series, window: int) -> pd.Series:
        return series.ewm(span=window, adjust=False).mean()

    @staticmethod
    def macd(
        close: pd.Series, fast: int = 12, slow: int = 26, signal: int = 9
    ) -> pd.DataFrame:
        ema_fast = TechnicalIndicators.ema(close, fast)
        ema_slow = TechnicalIndicators.ema(close, slow)
        dif = ema_fast - ema_slow
        dea = TechnicalIndicators.ema(dif, signal)
        hist = 2 * (dif - dea)
        return pd.DataFrame({"dif": dif, "dea": dea, "hist": hist})

    @staticmethod
    def rsi(close: pd.Series, window: int = 14) -> pd.Series:
        delta = close.diff()
        gain = delta.clip(lower=0)
        loss = (-delta).clip(lower=0)
        avg_gain = gain.ewm(alpha=1 / window, min_periods=window, adjust=False).mean()
        avg_loss = loss.ewm(alpha=1 / window, min_periods=window, adjust=False).mean()
        rs = avg_gain / avg_loss.replace(0, np.nan)
        return 100 - (100 / (1 + rs))

    @staticmethod
    def bollinger(
        close: pd.Series, window: int = 20, num_std: float = 2.0
    ) -> pd.DataFrame:
        mid = TechnicalIndicators.sma(close, window)
        std = close.rolling(window, min_periods=window).std()
        return pd.DataFrame(
            {
                "mid": mid,
                "upper": mid + num_std * std,
                "lower": mid - num_std * std,
            }
        )

    @staticmethod
    def atr(
        high: pd.Series, low: pd.Series, close: pd.Series, window: int = 14
    ) -> pd.Series:
        prev_close = close.shift(1)
        tr = pd.concat(
            [
                high - low,
                (high - prev_close).abs(),
                (low - prev_close).abs(),
            ],
            axis=1,
        ).max(axis=1)
        return tr.rolling(window, min_periods=window).mean()

    @staticmethod
    def kdj(
        high: pd.Series, low: pd.Series, close: pd.Series, n: int = 9
    ) -> pd.DataFrame:
        lowest = low.rolling(n, min_periods=n).min()
        highest = high.rolling(n, min_periods=n).max()
        rsv = (close - lowest) / (highest - lowest).replace(0, np.nan) * 100
        k = rsv.ewm(com=2, adjust=False).mean()
        d = k.ewm(com=2, adjust=False).mean()
        j = 3 * k - 2 * d
        return pd.DataFrame({"k": k, "d": d, "j": j})

    @staticmethod
    def adx(
        high: pd.Series, low: pd.Series, close: pd.Series, window: int = 14
    ) -> pd.Series:
        up = high.diff()
        down = -low.diff()
        plus_dm = np.where((up > down) & (up > 0), up, 0.0)
        minus_dm = np.where((down > up) & (down > 0), down, 0.0)
        atr = TechnicalIndicators.atr(high, low, close, window)
        plus_di = 100 * pd.Series(plus_dm, index=close.index).ewm(
            alpha=1 / window, adjust=False
        ).mean() / atr.replace(0, np.nan)
        minus_di = 100 * pd.Series(minus_dm, index=close.index).ewm(
            alpha=1 / window, adjust=False
        ).mean() / atr.replace(0, np.nan)
        dx = (plus_di - minus_di).abs() / (plus_di + minus_di).replace(0, np.nan) * 100
        return dx.ewm(alpha=1 / window, adjust=False).mean()

    @staticmethod
    def returns(close: pd.Series) -> pd.Series:
        return close.pct_change()

    @staticmethod
    def volatility(close: pd.Series, window: int = 20) -> pd.Series:
        return TechnicalIndicators.returns(close).rolling(window).std() * np.sqrt(252)
