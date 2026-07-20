"""数据挖掘：因子统计、相关性、季节性、波动特征。"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import numpy as np
import pandas as pd

from qt_app.core.indicators import TechnicalIndicators as TI


@dataclass
class MiningReport:
    summary: dict[str, Any]
    factor_stats: pd.DataFrame
    corr: pd.DataFrame
    monthly_returns: pd.Series
    notes: list[str]


class DataMiner:
    def analyze(self, df: pd.DataFrame) -> MiningReport:
        data = df.copy()
        close = data["close"]
        ret = close.pct_change()

        data["sma20"] = TI.sma(close, 20)
        data["sma60"] = TI.sma(close, 60)
        data["rsi14"] = TI.rsi(close, 14)
        data["vol20"] = TI.volatility(close, 20)
        macd = TI.macd(close)
        data["macd_hist"] = macd["hist"]
        data["ret1"] = ret
        data["ret5"] = close.pct_change(5)
        data["ret20"] = close.pct_change(20)

        summary = {
            "bars": int(len(data)),
            "start": str(data["date"].iloc[0].date()) if "date" in data.columns else "",
            "end": str(data["date"].iloc[-1].date()) if "date" in data.columns else "",
            "total_return": float(close.iloc[-1] / close.iloc[0] - 1),
            "ann_vol": float(ret.std() * np.sqrt(252)),
            "skew": float(ret.skew()),
            "kurtosis": float(ret.kurtosis()),
            "max_drawdown": float(self._max_drawdown(close)),
            "avg_volume": float(data["volume"].mean()) if "volume" in data.columns else 0.0,
        }

        factors = ["sma20", "rsi14", "vol20", "macd_hist", "ret5", "ret20"]
        rows = []
        for f in factors:
            if f not in data.columns:
                continue
            x = data[f]
            # 次日收益相关性（信息含量粗测）
            corr = float(x.corr(ret.shift(-1)))
            rows.append(
                {
                    "factor": f,
                    "mean": float(x.mean()),
                    "std": float(x.std()),
                    "ic_next_ret": corr,
                    "ic_abs": abs(corr),
                }
            )
        factor_stats = pd.DataFrame(rows).sort_values("ic_abs", ascending=False)

        corr_cols = [c for c in ["ret1", "rsi14", "vol20", "macd_hist", "ret5"] if c in data.columns]
        corr = data[corr_cols].corr()

        monthly = pd.Series(dtype=float)
        notes: list[str] = []
        if "date" in data.columns:
            tmp = data.set_index("date")
            monthly = tmp["close"].resample("ME").last().pct_change().dropna()
            if len(monthly):
                best = monthly.idxmax()
                worst = monthly.idxmin()
                notes.append(
                    f"历史最佳月份 {best.strftime('%Y-%m')} 收益 {monthly.max():.2%}；"
                    f"最差 {worst.strftime('%Y-%m')} 收益 {monthly.min():.2%}。"
                )

        if summary["skew"] < -0.5:
            notes.append("收益分布左偏，尾部下跌风险需关注，适合加止损类策略。")
        if summary["ann_vol"] > 0.35:
            notes.append("年化波动偏高，网格/ATR 止损类策略可能更稳健。")
        if len(factor_stats) and factor_stats.iloc[0]["ic_abs"] > 0.05:
            top = factor_stats.iloc[0]
            notes.append(
                f"因子 {top['factor']} 对次日收益 IC≈{top['ic_next_ret']:.3f}，相对更有短线信息含量。"
            )
        if not notes:
            notes.append("样本特征平稳，建议结合回测对比多策略后再实盘。")

        return MiningReport(summary, factor_stats, corr, monthly, notes)

    @staticmethod
    def _max_drawdown(close: pd.Series) -> float:
        peak = close.cummax()
        dd = close / peak - 1
        return float(dd.min())
