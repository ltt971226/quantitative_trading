"""应用核心引擎：串联数据、策略选择、回测、交易通道。"""

from __future__ import annotations

from typing import Any, Optional

import pandas as pd

from config.settings import get_config
from qt_app.backtest.engine import BacktestEngine, BacktestResult
from qt_app.broker.base import BrokerBase
from qt_app.broker.paper_broker import PaperBroker
from qt_app.broker.qmt_broker import QMTBroker
from qt_app.data.provider import DataProvider
from qt_app.mining.analyzer import DataMiner, MiningReport
from qt_app.strategies.registry import get_registry
from qt_app.strategies.selector import SelectionResult, StrategySelector

from .events import EventBus


class TradingEngine:
    def __init__(self) -> None:
        self.config = get_config()
        self.bus = EventBus()
        self.data = DataProvider()
        self.selector = StrategySelector()
        self.backtester = BacktestEngine()
        self.miner = DataMiner()
        self.registry = get_registry()
        self.broker: BrokerBase = PaperBroker(self.config.initial_cash)
        self._df_cache: dict[str, pd.DataFrame] = {}

    def connect_broker(self, prefer_qmt: bool = True) -> tuple[bool, str]:
        # 每次重连重新读 .env，避免改完配置还要重启进程
        self.config = get_config()
        checklist = self.qmt_checklist()

        if prefer_qmt and self.config.qmt.configured:
            qmt = QMTBroker(self.config.qmt)
            ok = qmt.connect()
            if ok:
                self.broker = qmt
                self.bus.emit("broker_connected", self.broker.name)
                return True, "已连接国金 QMT"
            msg = qmt.last_error
            self.broker = PaperBroker(self.config.initial_cash)
            self.broker.connect()
            self.bus.emit("broker_connected", self.broker.name)
            return False, f"QMT 连接失败，已回退模拟盘：{msg}\n\n{checklist}"

        self.broker = PaperBroker(self.config.initial_cash)
        self.broker.connect()
        self.bus.emit("broker_connected", self.broker.name)
        missing = []
        if not self.config.qmt.account_id:
            missing.append("未设置 QMT_ACCOUNT_ID")
        if not self.config.qmt.userdata_path:
            missing.append("未设置 QMT_USERDATA_PATH（miniQMT 的 userdata_mini 目录）")
        reason = "；".join(missing) if missing else "配置不完整"
        return True, f"当前为本地模拟盘（{reason}）\n\n{checklist}"

    def qmt_checklist(self) -> str:
        """给人看的接入自检说明。"""
        lines = ["【实盘接入清单】"]
        acc = bool(self.config.qmt.account_id)
        path = bool(self.config.qmt.userdata_path)
        lines.append(f"1. .env 账号: {'OK' if acc else '缺失 QMT_ACCOUNT_ID'}")
        lines.append(
            f"2. .env 路径: {'OK -> ' + self.config.qmt.userdata_path if path else '缺失 QMT_USERDATA_PATH'}"
        )
        try:
            import xtquant  # noqa: F401

            lines.append("3. Python xtquant: OK（可 import）")
        except ImportError:
            lines.append(
                "3. Python xtquant: 未安装 — 需安装国金 miniQMT，"
                "并把客户端自带的 xtquant 加入 quant 环境"
            )
        lines.append(
            "4. 先打开并登录国金 miniQMT 客户端（密码在客户端输入，本软件不收密码）"
        )
        lines.append("5. 客户端保持运行，再点界面「重新连接交易通道」")
        return "\n".join(lines)

    def load_bars(
        self, symbol: str, start: str | None = None, end: str | None = None
    ) -> pd.DataFrame:
        df = self.data.get_daily(symbol, start=start, end=end)
        if df is None or df.empty or "close" not in df.columns:
            detail = self.data.last_error or "未知原因"
            raise RuntimeError(f"未能获取 {symbol} 行情（已尝试多数据源）：{detail}")
        self._df_cache[symbol] = df
        self.bus.emit("data_loaded", symbol, len(df))
        return df

    def auto_select(self, symbol: str) -> SelectionResult:
        df = self._df_cache.get(symbol)
        if df is None or df.empty:
            df = self.load_bars(symbol)
        result = self.selector.select(df)
        self.bus.emit("strategy_selected", result)
        return result

    def run_backtest(
        self, symbol: str, strategy_id: str | None = None
    ) -> BacktestResult:
        df = self._df_cache.get(symbol)
        if df is None or df.empty:
            df = self.load_bars(symbol)
        if strategy_id is None:
            sel = self.selector.select(df)
            strategy_id = sel.primary_id
        strategy = self.registry.create(strategy_id)
        result = self.backtester.run(df, strategy)
        self.bus.emit("backtest_done", result)
        return result

    def compare_strategies(self, symbol: str, ids: list[str] | None = None) -> pd.DataFrame:
        df = self._df_cache.get(symbol)
        if df is None or df.empty:
            df = self.load_bars(symbol)
        ids = ids or self.registry.all_ids()
        return self.backtester.compare(df, ids)

    def mine(self, symbol: str) -> MiningReport:
        df = self._df_cache.get(symbol)
        if df is None or df.empty:
            df = self.load_bars(symbol)
        report = self.miner.analyze(df)
        self.bus.emit("mining_done", report)
        return report

    def account_snapshot(self) -> dict[str, Any]:
        if not self.broker.is_connected():
            self.broker.connect()
        return self.broker.get_account()
