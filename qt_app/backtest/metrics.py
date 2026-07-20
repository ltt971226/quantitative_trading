"""回测绩效指标。"""

from __future__ import annotations

import numpy as np
import pandas as pd


def performance_metrics(equity: pd.Series, risk_free: float = 0.02) -> dict[str, float]:
    if equity is None or len(equity) < 2:
        return {}

    ret = equity.pct_change().dropna()
    total_return = float(equity.iloc[-1] / equity.iloc[0] - 1)
    n_days = max((equity.index[-1] - equity.index[0]).days, 1) if hasattr(equity.index, "dtype") else len(equity)
    # 若 index 非 datetime，用交易日近似
    try:
        years = max(n_days / 365.25, 1 / 252)
    except Exception:
        years = len(equity) / 252
    ann_return = float((1 + total_return) ** (1 / years) - 1) if years > 0 else 0.0
    ann_vol = float(ret.std() * np.sqrt(252)) if len(ret) else 0.0
    downside = ret[ret < 0]
    downside_vol = float(downside.std() * np.sqrt(252)) if len(downside) else 0.0
    sharpe = (ann_return - risk_free) / ann_vol if ann_vol > 1e-12 else 0.0
    sortino = (ann_return - risk_free) / downside_vol if downside_vol > 1e-12 else 0.0
    peak = equity.cummax()
    dd = equity / peak - 1
    max_dd = float(dd.min()) if len(dd) else 0.0
    calmar = ann_return / abs(max_dd) if abs(max_dd) > 1e-12 else 0.0
    win_rate = float((ret > 0).mean()) if len(ret) else 0.0

    return {
        "total_return": total_return,
        "ann_return": ann_return,
        "ann_vol": ann_vol,
        "sharpe": sharpe,
        "sortino": sortino,
        "max_drawdown": max_dd,
        "calmar": calmar,
        "win_rate": win_rate,
        "trades_proxy": float((ret != 0).sum()),
    }
