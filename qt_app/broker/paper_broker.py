"""本地模拟盘，未配置 QMT 时默认使用。"""

from __future__ import annotations

from typing import Any

from .base import BrokerBase, OrderRequest, OrderSide


class PaperBroker(BrokerBase):
    name = "paper"

    def __init__(self, cash: float = 1_000_000.0) -> None:
        self._cash = cash
        self._positions: dict[str, dict[str, Any]] = {}
        self._connected = False
        self._orders: list[dict[str, Any]] = []

    def connect(self) -> bool:
        self._connected = True
        return True

    def disconnect(self) -> None:
        self._connected = False

    def is_connected(self) -> bool:
        return self._connected

    def get_account(self) -> dict[str, Any]:
        market_value = sum(
            p["volume"] * p.get("last_price", p["cost_price"]) for p in self._positions.values()
        )
        return {
            "account_type": "paper",
            "cash": self._cash,
            "market_value": market_value,
            "total_asset": self._cash + market_value,
        }

    def get_positions(self) -> list[dict[str, Any]]:
        return list(self._positions.values())

    def place_order(self, order: OrderRequest) -> dict[str, Any]:
        if not self._connected:
            raise RuntimeError("模拟盘未连接")
        price = float(order.price or 0)
        if price <= 0:
            raise ValueError("模拟盘下单需要价格")
        notional = price * order.volume
        if order.side == OrderSide.BUY:
            if notional > self._cash:
                raise ValueError("可用资金不足")
            self._cash -= notional
            pos = self._positions.get(order.symbol, {"symbol": order.symbol, "volume": 0, "cost_price": 0.0})
            total_cost = pos["cost_price"] * pos["volume"] + notional
            pos["volume"] += order.volume
            pos["cost_price"] = total_cost / pos["volume"] if pos["volume"] else 0
            pos["last_price"] = price
            self._positions[order.symbol] = pos
        else:
            pos = self._positions.get(order.symbol)
            if not pos or pos["volume"] < order.volume:
                raise ValueError("可用持仓不足")
            pos["volume"] -= order.volume
            pos["last_price"] = price
            self._cash += notional
            if pos["volume"] == 0:
                del self._positions[order.symbol]
            else:
                self._positions[order.symbol] = pos

        rec = {
            "status": "filled",
            "symbol": order.symbol,
            "side": order.side.value,
            "volume": order.volume,
            "price": price,
            "remark": order.remark or "paper",
        }
        self._orders.append(rec)
        return rec
