"""全局配置：凭证与路径仅从环境变量 / .env 读取，禁止硬编码。"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]


def reload_env() -> None:
    """允许运行中修改 .env 后重新加载。"""
    load_dotenv(ROOT / ".env", override=True)


reload_env()

DATA_DIR = ROOT / "data"
CACHE_DIR = DATA_DIR / "cache"
BACKTEST_DIR = DATA_DIR / "backtest"
MINING_DIR = DATA_DIR / "mining"
LOG_DIR = ROOT / "logs"

for _p in (DATA_DIR, CACHE_DIR, BACKTEST_DIR, MINING_DIR, LOG_DIR):
    _p.mkdir(parents=True, exist_ok=True)


@dataclass
class QMTConfig:
    """国金 QMT / miniQMT 连接配置。"""

    account_id: str = field(default_factory=lambda: os.getenv("QMT_ACCOUNT_ID", ""))
    # 路径示例: D:/国金QMT交易端/userdata_mini
    userdata_path: str = field(
        default_factory=lambda: os.getenv("QMT_USERDATA_PATH", "")
    )
    session_id: int = field(
        default_factory=lambda: int(os.getenv("QMT_SESSION_ID", "123456"))
    )
    # paper / live；默认 paper 更安全
    mode: str = field(default_factory=lambda: os.getenv("QMT_MODE", "paper"))

    @property
    def configured(self) -> bool:
        return bool(self.account_id and self.userdata_path)


@dataclass
class AppConfig:
    initial_cash: float = field(
        default_factory=lambda: float(os.getenv("INITIAL_CASH", "1000000"))
    )
    commission_rate: float = field(
        default_factory=lambda: float(os.getenv("COMMISSION_RATE", "0.0003"))
    )
    stamp_tax: float = field(
        default_factory=lambda: float(os.getenv("STAMP_TAX", "0.001"))
    )
    slippage: float = field(
        default_factory=lambda: float(os.getenv("SLIPPAGE", "0.001"))
    )
    default_benchmark: str = field(
        default_factory=lambda: os.getenv("DEFAULT_BENCHMARK", "000300")
    )
    qmt: QMTConfig = field(default_factory=QMTConfig)


def get_config() -> AppConfig:
    reload_env()
    return AppConfig()
