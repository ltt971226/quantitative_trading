"""数据层。注意避免在此聚合导入造成环依赖。"""

__all__ = ["DataProvider", "MarketRegime", "RegimeDetector"]


def __getattr__(name: str):
    if name == "DataProvider":
        from .provider import DataProvider

        return DataProvider
    if name in {"MarketRegime", "RegimeDetector"}:
        from . import market_regime

        return getattr(market_regime, name)
    raise AttributeError(name)
