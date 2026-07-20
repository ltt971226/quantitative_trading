"""国金证券 QMT（miniQMT + xtquant）适配层。

使用前请：
1. 安装并登录国金 QMT / miniQMT 客户端
2. 在 .env 配置 QMT_ACCOUNT_ID、QMT_USERDATA_PATH
3. 确保 Python 可 import xtquant（通常随客户端或官网 SDK）

本模块不会保存或打印交易密码；客户端侧完成登录即可。
"""

from __future__ import annotations

from typing import Any

from config.settings import QMTConfig, get_config

from .base import BrokerBase, OrderRequest, OrderSide


class QMTBroker(BrokerBase):
    name = "qmt"

    def __init__(self, config: QMTConfig | None = None) -> None:
        self.config = config or get_config().qmt
        self._connected = False
        self._trader = None
        self._account = None
        self._last_error = ""

    @property
    def last_error(self) -> str:
        return self._last_error

    def connect(self) -> bool:
        if not self.config.configured:
            self._last_error = (
                "未配置 QMT：请在 .env 设置 QMT_ACCOUNT_ID 与 QMT_USERDATA_PATH"
            )
            return False
        try:
            from xtquant.xttrader import XtQuantTrader
            from xtquant.xttype import StockAccount
        except ImportError as exc:
            self._last_error = (
                f"未安装 xtquant，请先启动国金 miniQMT 并配置 Python 路径。详情: {exc}"
            )
            return False

        try:
            session_id = self.config.session_id
            trader = XtQuantTrader(self.config.userdata_path, session_id)
            trader.start()
            connect_result = trader.connect()
            if connect_result != 0:
                self._last_error = f"xtquant connect 失败, code={connect_result}"
                return False
            account = StockAccount(self.config.account_id)
            subscribe_result = trader.subscribe(account)
            if subscribe_result != 0:
                self._last_error = f"账户订阅失败, code={subscribe_result}"
                return False
            self._trader = trader
            self._account = account
            self._connected = True
            self._last_error = ""
            return True
        except Exception as exc:  # noqa: BLE001
            self._last_error = str(exc)
            self._connected = False
            return False

    def disconnect(self) -> None:
        try:
            if self._trader is not None:
                self._trader.stop()
        except Exception:
            pass
        self._trader = None
        self._account = None
        self._connected = False

    def is_connected(self) -> bool:
        return self._connected and self._trader is not None

    def get_account(self) -> dict[str, Any]:
        self._ensure()
        try:
            asset = self._trader.query_stock_asset(self._account)
            if asset is None:
                return {"account_type": "qmt", "cash": 0, "total_asset": 0}
            return {
                "account_type": "qmt",
                "account_id": self.config.account_id,
                "cash": getattr(asset, "cash", 0),
                "market_value": getattr(asset, "market_value", 0),
                "total_asset": getattr(asset, "total_asset", 0),
            }
        except Exception as exc:  # noqa: BLE001
            self._last_error = str(exc)
            return {"account_type": "qmt", "error": str(exc)}

    def get_positions(self) -> list[dict[str, Any]]:
        self._ensure()
        try:
            positions = self._trader.query_stock_positions(self._account) or []
            out = []
            for p in positions:
                out.append(
                    {
                        "symbol": getattr(p, "stock_code", ""),
                        "volume": getattr(p, "volume", 0),
                        "can_use": getattr(p, "can_use_volume", 0),
                        "cost_price": getattr(p, "avg_price", 0),
                        "last_price": getattr(p, "last_price", 0),
                    }
                )
            return out
        except Exception as exc:  # noqa: BLE001
            self._last_error = str(exc)
            return []

    def place_order(self, order: OrderRequest) -> dict[str, Any]:
        self._ensure()
        try:
            from xtquant import xtconstant
        except ImportError as exc:
            raise RuntimeError("xtquant 不可用") from exc

        code = self._normalize_symbol(order.symbol)
        if order.side == OrderSide.BUY:
            side = xtconstant.STOCK_BUY
        else:
            side = xtconstant.STOCK_SELL

        price_type = xtconstant.LATEST_PRICE
        price = order.price or 0
        if order.price is not None:
            price_type = xtconstant.FIX_PRICE

        order_id = self._trader.order_stock(
            self._account,
            code,
            side,
            order.volume,
            price_type,
            price,
            "qt_app",
            order.remark or strategy_tag(order),
        )
        return {
            "status": "submitted" if order_id else "failed",
            "order_id": order_id,
            "symbol": code,
            "side": order.side.value,
            "volume": order.volume,
            "price": price,
        }

    def _ensure(self) -> None:
        if not self.is_connected():
            raise RuntimeError(self._last_error or "QMT 未连接")

    @staticmethod
    def _normalize_symbol(symbol: str) -> str:
        s = symbol.strip()
        if "." in s:
            return s
        if s.startswith(("5", "6", "9")):
            return f"{s}.SH"
        return f"{s}.SZ"


def strategy_tag(order: OrderRequest) -> str:
    return order.remark or "manual"
