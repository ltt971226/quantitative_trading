"""事件驱动简化回测：日频、全仓切换、含佣金/印花税/滑点。"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

import numpy as np
import pandas as pd

from config.settings import get_config
from qt_app.strategies.base import Signal, Strategy

from .metrics import performance_metrics


@dataclass
class BacktestResult:
    equity: pd.Series
    positions: pd.Series
    trades: pd.DataFrame
    metrics: dict[str, float]
    signals: pd.Series
    meta: dict[str, Any] = field(default_factory=dict)


class BacktestEngine:
    def __init__(
        self,
        initial_cash: float | None = None,
        commission_rate: float | None = None,
        stamp_tax: float | None = None,
        slippage: float | None = None,
    ) -> None:
        cfg = get_config()
        self.initial_cash = initial_cash if initial_cash is not None else cfg.initial_cash
        self.commission_rate = (
            commission_rate if commission_rate is not None else cfg.commission_rate
        )
        self.stamp_tax = stamp_tax if stamp_tax is not None else cfg.stamp_tax
        self.slippage = slippage if slippage is not None else cfg.slippage

    def run(self, df: pd.DataFrame, strategy: Strategy) -> BacktestResult:
        data = df.copy().reset_index(drop=True)
        if "date" in data.columns:
            data = data.sort_values("date").reset_index(drop=True)

        signals = strategy.generate_signals(data).astype(int)
        cash = float(self.initial_cash)
        position = 0  # 股数
        equity_list: list[float] = []
        pos_list: list[int] = []
        trade_rows: list[dict[str, Any]] = []

        for i, row in data.iterrows():
            price = float(row["close"])
            sig = int(signals.iloc[i])

            # 次日开盘近似：用当日收盘+滑点成交
            if sig == Signal.BUY and position == 0 and cash > 0:
                exec_price = price * (1 + self.slippage)
                shares = int(cash / exec_price / 100) * 100
                if shares >= 100:
                    cost = shares * exec_price
                    fee = cost * self.commission_rate
                    cash -= cost + fee
                    position = shares
                    trade_rows.append(
                        {
                            "date": row.get("date", i),
                            "side": "BUY",
                            "price": exec_price,
                            "shares": shares,
                            "fee": fee,
                        }
                    )
            elif sig == Signal.SELL and position > 0:
                exec_price = price * (1 - self.slippage)
                proceeds = position * exec_price
                fee = proceeds * self.commission_rate + proceeds * self.stamp_tax
                cash += proceeds - fee
                trade_rows.append(
                    {
                        "date": row.get("date", i),
                        "side": "SELL",
                        "price": exec_price,
                        "shares": position,
                        "fee": fee,
                    }
                )
                position = 0

            equity_list.append(cash + position * price)
            pos_list.append(position)

        idx = pd.to_datetime(data["date"]) if "date" in data.columns else pd.RangeIndex(len(data))
        equity = pd.Series(equity_list, index=idx, name="equity")
        positions = pd.Series(pos_list, index=idx, name="position")
        trades = pd.DataFrame(trade_rows)
        metrics = performance_metrics(equity)
        metrics["n_trades"] = float(len(trades))
        metrics["final_equity"] = float(equity.iloc[-1]) if len(equity) else self.initial_cash

        return BacktestResult(
            equity=equity,
            positions=positions,
            trades=trades,
            metrics=metrics,
            signals=pd.Series(signals.values, index=idx),
            meta={"strategy_id": strategy.meta.id, "params": strategy.params},
        )

    def compare(
        self, df: pd.DataFrame, strategy_ids: list[str]
    ) -> pd.DataFrame:
        from qt_app.strategies.registry import get_registry

        reg = get_registry()
        rows = []
        for sid in strategy_ids:
            strat = reg.create(sid)
            result = self.run(df, strat)
            row = {"strategy_id": sid, "name": strat.meta.name, **result.metrics}
            rows.append(row)
        return pd.DataFrame(rows).sort_values("sharpe", ascending=False)
