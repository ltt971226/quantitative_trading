"""内置经典量化策略集合（趋势 / 震荡 / 动量 / 波动 等主流范式）。"""

from __future__ import annotations

import numpy as np
import pandas as pd

from qt_app.core.indicators import TechnicalIndicators as TI
from qt_app.data.market_regime import MarketRegime

from .base import Signal, Strategy, StrategyMeta
from .registry import get_registry

R = get_registry()


@R.register
class DualMAStrategy(Strategy):
    meta = StrategyMeta(
        id="dual_ma",
        name="双均线交叉",
        category="趋势跟踪",
        description="短均线上穿长均线买入，下穿卖出。经典趋势策略。",
        suited_regimes=[MarketRegime.BULL_TREND, MarketRegime.BEAR_TREND],
        params={"fast": 5, "slow": 20},
    )

    def generate_signals(self, df: pd.DataFrame) -> pd.Series:
        fast = TI.sma(df["close"], int(self.params["fast"]))
        slow = TI.sma(df["close"], int(self.params["slow"]))
        sig = pd.Series(Signal.HOLD, index=df.index, dtype=int)
        cross_up = (fast > slow) & (fast.shift(1) <= slow.shift(1))
        cross_dn = (fast < slow) & (fast.shift(1) >= slow.shift(1))
        sig[cross_up] = Signal.BUY
        sig[cross_dn] = Signal.SELL
        return sig


@R.register
class MACDTrendStrategy(Strategy):
    meta = StrategyMeta(
        id="macd_trend",
        name="MACD 趋势",
        category="趋势跟踪",
        description="DIF 上穿 DEA 买入，下穿卖出。",
        suited_regimes=[MarketRegime.BULL_TREND, MarketRegime.BEAR_TREND],
        params={"fast": 12, "slow": 26, "signal": 9},
    )

    def generate_signals(self, df: pd.DataFrame) -> pd.Series:
        macd = TI.macd(
            df["close"],
            int(self.params["fast"]),
            int(self.params["slow"]),
            int(self.params["signal"]),
        )
        sig = pd.Series(Signal.HOLD, index=df.index, dtype=int)
        up = (macd["dif"] > macd["dea"]) & (macd["dif"].shift(1) <= macd["dea"].shift(1))
        dn = (macd["dif"] < macd["dea"]) & (macd["dif"].shift(1) >= macd["dea"].shift(1))
        sig[up] = Signal.BUY
        sig[dn] = Signal.SELL
        return sig


@R.register
class RSIMeanReversionStrategy(Strategy):
    meta = StrategyMeta(
        id="rsi_mean_reversion",
        name="RSI 均值回归",
        category="均值回归",
        description="RSI 超卖买入、超买卖出。",
        suited_regimes=[MarketRegime.RANGE, MarketRegime.BEAR_TREND],
        params={"window": 14, "oversold": 30, "overbought": 70},
    )

    def generate_signals(self, df: pd.DataFrame) -> pd.Series:
        rsi = TI.rsi(df["close"], int(self.params["window"]))
        sig = pd.Series(Signal.HOLD, index=df.index, dtype=int)
        sig[rsi < float(self.params["oversold"])] = Signal.BUY
        sig[rsi > float(self.params["overbought"])] = Signal.SELL
        return sig


@R.register
class BollingerReversionStrategy(Strategy):
    meta = StrategyMeta(
        id="bollinger_reversion",
        name="布林带回归",
        category="均值回归",
        description="跌破下轨买入，突破上轨卖出。",
        suited_regimes=[MarketRegime.RANGE, MarketRegime.HIGH_VOL],
        params={"window": 20, "num_std": 2.0},
    )

    def generate_signals(self, df: pd.DataFrame) -> pd.Series:
        bb = TI.bollinger(df["close"], int(self.params["window"]), float(self.params["num_std"]))
        sig = pd.Series(Signal.HOLD, index=df.index, dtype=int)
        sig[df["close"] < bb["lower"]] = Signal.BUY
        sig[df["close"] > bb["upper"]] = Signal.SELL
        return sig


@R.register
class BreakoutStrategy(Strategy):
    meta = StrategyMeta(
        id="breakout",
        name="N日突破",
        category="突破",
        description="收盘价突破近 N 日高点买入，跌破近 M 日低点卖出（海龟简化）。",
        suited_regimes=[MarketRegime.BULL_TREND],
        params={"entry_n": 20, "exit_n": 10},
    )

    def generate_signals(self, df: pd.DataFrame) -> pd.Series:
        n = int(self.params["entry_n"])
        m = int(self.params["exit_n"])
        hh = df["high"].rolling(n).max().shift(1)
        ll = df["low"].rolling(m).min().shift(1)
        sig = pd.Series(Signal.HOLD, index=df.index, dtype=int)
        sig[df["close"] > hh] = Signal.BUY
        sig[df["close"] < ll] = Signal.SELL
        return sig


@R.register
class TurtleStrategy(Strategy):
    meta = StrategyMeta(
        id="turtle",
        name="海龟交易法则",
        category="突破",
        description="唐奇安通道突破入场，配合 ATR 仓位思路（信号层）。",
        suited_regimes=[MarketRegime.BULL_TREND],
        params={"entry_n": 20, "exit_n": 10},
    )

    def generate_signals(self, df: pd.DataFrame) -> pd.Series:
        # 与 Breakout 同族，保留独立 id 便于对比参数
        return BreakoutStrategy(**self.params).generate_signals(df)


@R.register
class MomentumStrategy(Strategy):
    meta = StrategyMeta(
        id="momentum",
        name="价格动量",
        category="动量",
        description="过去 N 日收益率高于阈值做多，低于阈值做空/平仓。",
        suited_regimes=[MarketRegime.BULL_TREND],
        params={"lookback": 20, "threshold": 0.0},
    )

    def generate_signals(self, df: pd.DataFrame) -> pd.Series:
        ret = df["close"].pct_change(int(self.params["lookback"]))
        thr = float(self.params["threshold"])
        sig = pd.Series(Signal.HOLD, index=df.index, dtype=int)
        sig[ret > thr] = Signal.BUY
        sig[ret < -thr] = Signal.SELL
        return sig


@R.register
class KDJOscillatorStrategy(Strategy):
    meta = StrategyMeta(
        id="kdj_oscillator",
        name="KDJ 金叉死叉",
        category="震荡",
        description="K 上穿 D 且低位买入，K 下穿 D 且高位卖出。",
        suited_regimes=[MarketRegime.RANGE],
        params={"n": 9, "low": 20, "high": 80},
    )

    def generate_signals(self, df: pd.DataFrame) -> pd.Series:
        kdj = TI.kdj(df["high"], df["low"], df["close"], int(self.params["n"]))
        sig = pd.Series(Signal.HOLD, index=df.index, dtype=int)
        gold = (kdj["k"] > kdj["d"]) & (kdj["k"].shift(1) <= kdj["d"].shift(1))
        dead = (kdj["k"] < kdj["d"]) & (kdj["k"].shift(1) >= kdj["d"].shift(1))
        sig[gold & (kdj["k"] < float(self.params["low"]))] = Signal.BUY
        sig[dead & (kdj["k"] > float(self.params["high"]))] = Signal.SELL
        return sig


@R.register
class GridLikeStrategy(Strategy):
    meta = StrategyMeta(
        id="grid_like",
        name="网格交易（信号版）",
        category="网格",
        description="相对中枢偏离超过网格步长时反向交易。",
        suited_regimes=[MarketRegime.RANGE, MarketRegime.HIGH_VOL],
        params={"window": 60, "grid_pct": 0.03},
    )

    def generate_signals(self, df: pd.DataFrame) -> pd.Series:
        mid = TI.sma(df["close"], int(self.params["window"]))
        step = float(self.params["grid_pct"])
        dev = (df["close"] - mid) / mid.replace(0, np.nan)
        sig = pd.Series(Signal.HOLD, index=df.index, dtype=int)
        sig[dev <= -step] = Signal.BUY
        sig[dev >= step] = Signal.SELL
        return sig


@R.register
class MeanReversionZScoreStrategy(Strategy):
    meta = StrategyMeta(
        id="mean_reversion_zscore",
        name="Z-Score 均值回归",
        category="均值回归",
        description="价格相对均线的 z-score 超阈值反向开仓。",
        suited_regimes=[MarketRegime.RANGE],
        params={"window": 20, "entry_z": 2.0},
    )

    def generate_signals(self, df: pd.DataFrame) -> pd.Series:
        w = int(self.params["window"])
        mean = df["close"].rolling(w).mean()
        std = df["close"].rolling(w).std()
        z = (df["close"] - mean) / std.replace(0, np.nan)
        ez = float(self.params["entry_z"])
        sig = pd.Series(Signal.HOLD, index=df.index, dtype=int)
        sig[z <= -ez] = Signal.BUY
        sig[z >= ez] = Signal.SELL
        return sig


@R.register
class VolatilityBreakoutStrategy(Strategy):
    meta = StrategyMeta(
        id="volatility_breakout",
        name="波动率突破",
        category="突破",
        description="当日振幅相对 ATR 放大且收阳买入，收阴卖出。",
        suited_regimes=[MarketRegime.HIGH_VOL, MarketRegime.BULL_TREND],
        params={"atr_n": 14, "mult": 1.5},
    )

    def generate_signals(self, df: pd.DataFrame) -> pd.Series:
        atr = TI.atr(df["high"], df["low"], df["close"], int(self.params["atr_n"]))
        rng = df["high"] - df["low"]
        sig = pd.Series(Signal.HOLD, index=df.index, dtype=int)
        boom = rng > float(self.params["mult"]) * atr
        sig[boom & (df["close"] > df["open"])] = Signal.BUY
        sig[boom & (df["close"] < df["open"])] = Signal.SELL
        return sig


@R.register
class ATRStopTrendStrategy(Strategy):
    meta = StrategyMeta(
        id="atr_stop",
        name="ATR 跟踪止损趋势",
        category="趋势跟踪",
        description="均线多头时持有，跌破 ATR 跟踪止损线卖出。",
        suited_regimes=[MarketRegime.HIGH_VOL, MarketRegime.BEAR_TREND, MarketRegime.BULL_TREND],
        params={"ma": 20, "atr_n": 14, "atr_mult": 2.0},
    )

    def generate_signals(self, df: pd.DataFrame) -> pd.Series:
        ma = TI.sma(df["close"], int(self.params["ma"]))
        atr = TI.atr(df["high"], df["low"], df["close"], int(self.params["atr_n"]))
        stop = df["close"].cummax() - float(self.params["atr_mult"]) * atr
        # 简化：价格在均线上方买入，跌破 stop 卖出
        sig = pd.Series(Signal.HOLD, index=df.index, dtype=int)
        sig[(df["close"] > ma) & (df["close"].shift(1) <= ma.shift(1))] = Signal.BUY
        sig[df["close"] < stop] = Signal.SELL
        return sig


@R.register
class TripleMAStrategy(Strategy):
    meta = StrategyMeta(
        id="triple_ma",
        name="三均线趋势",
        category="趋势跟踪",
        description="短>中>长 多头排列买入，反之卖出。",
        suited_regimes=[MarketRegime.BULL_TREND, MarketRegime.BEAR_TREND],
        params={"fast": 5, "mid": 20, "slow": 60},
    )

    def generate_signals(self, df: pd.DataFrame) -> pd.Series:
        f = TI.sma(df["close"], int(self.params["fast"]))
        m = TI.sma(df["close"], int(self.params["mid"]))
        s = TI.sma(df["close"], int(self.params["slow"]))
        bull = (f > m) & (m > s)
        bear = (f < m) & (m < s)
        sig = pd.Series(Signal.HOLD, index=df.index, dtype=int)
        sig[bull & ~bull.shift(1).fillna(False)] = Signal.BUY
        sig[bear & ~bear.shift(1).fillna(False)] = Signal.SELL
        return sig


@R.register
class BiasStrategy(Strategy):
    meta = StrategyMeta(
        id="bias",
        name="乖离率",
        category="均值回归",
        description="乖离率过低买入、过高卖出。",
        suited_regimes=[MarketRegime.RANGE],
        params={"window": 20, "low": -0.05, "high": 0.05},
    )

    def generate_signals(self, df: pd.DataFrame) -> pd.Series:
        ma = TI.sma(df["close"], int(self.params["window"]))
        bias = (df["close"] - ma) / ma.replace(0, np.nan)
        sig = pd.Series(Signal.HOLD, index=df.index, dtype=int)
        sig[bias <= float(self.params["low"])] = Signal.BUY
        sig[bias >= float(self.params["high"])] = Signal.SELL
        return sig
