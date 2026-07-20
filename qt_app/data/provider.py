"""行情数据提供者：多源重试 + 本地缓存。"""

from __future__ import annotations

import hashlib
import io
import time
import urllib.request
from datetime import datetime, timedelta
from pathlib import Path

import pandas as pd

from config.settings import CACHE_DIR

HTTP_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    ),
    "Referer": "https://finance.sina.com.cn/",
}

COL_MAP = {
    "日期": "date",
    "开盘": "open",
    "收盘": "close",
    "最高": "high",
    "最低": "low",
    "成交量": "volume",
    "成交额": "amount",
    "date": "date",
    "open": "open",
    "close": "close",
    "high": "high",
    "low": "low",
    "volume": "volume",
    "amount": "amount",
}


class DataProvider:
    """统一 OHLCV 接口。symbol 使用 6 位代码，如 000001 / 600519。"""

    def __init__(self, cache_dir: Path | None = None) -> None:
        self.cache_dir = cache_dir or CACHE_DIR
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        self.last_error = ""

    def _cache_path(self, symbol: str, start: str, end: str, freq: str) -> Path:
        key = hashlib.md5(f"{symbol}_{start}_{end}_{freq}".encode()).hexdigest()
        return self.cache_dir / f"{symbol}_{freq}_{key}.parquet"

    def get_daily(
        self,
        symbol: str,
        start: str | None = None,
        end: str | None = None,
        use_cache: bool = True,
    ) -> pd.DataFrame:
        end = end or datetime.now().strftime("%Y%m%d")
        start = start or (datetime.now() - timedelta(days=365 * 3)).strftime("%Y%m%d")
        start = start.replace("-", "")
        end = end.replace("-", "")
        cache = self._cache_path(symbol, start, end, "daily")
        if use_cache and cache.exists():
            df = pd.read_parquet(cache)
            if not df.empty and "close" in df.columns:
                return self._normalize(df)

        df = self._fetch_daily_multi(symbol, start, end)
        if df.empty:
            return df
        try:
            df.to_parquet(cache)
        except Exception:
            pass
        return self._normalize(df)

    def _fetch_daily_multi(self, symbol: str, start: str, end: str) -> pd.DataFrame:
        errors: list[str] = []
        fetchers = [
            ("akshare-em", self._fetch_akshare_em),
            ("akshare-sina", self._fetch_akshare_sina),
            ("netease", self._fetch_netease),
        ]
        for name, fn in fetchers:
            for attempt in range(3):
                try:
                    df = fn(symbol, start, end)
                    if df is not None and not df.empty and "close" in df.columns:
                        self.last_error = ""
                        return df
                    errors.append(f"{name}: empty")
                except Exception as exc:  # noqa: BLE001
                    errors.append(f"{name}#{attempt + 1}: {exc}")
                    time.sleep(0.8 * (attempt + 1))
        self.last_error = " | ".join(errors[-6:])
        return pd.DataFrame()

    def _fetch_akshare_em(self, symbol: str, start: str, end: str) -> pd.DataFrame:
        import akshare as ak

        try:
            raw = ak.stock_zh_a_hist(
                symbol=symbol,
                period="daily",
                start_date=start,
                end_date=end,
                adjust="qfq",
            )
        except Exception:
            raw = ak.index_zh_a_hist(
                symbol=symbol,
                period="daily",
                start_date=start,
                end_date=end,
            )
        return self._standardize(raw, start, end)

    def _fetch_akshare_sina(self, symbol: str, start: str, end: str) -> pd.DataFrame:
        import akshare as ak

        prefix = "sh" if symbol.startswith(("5", "6", "9")) else "sz"
        if symbol.startswith(("000", "399")) and symbol in {
            "000001",
            "000300",
            "000905",
            "000852",
            "000688",
            "399001",
            "399006",
        }:
            # 常见指数走指数接口
            sina_sym = f"sh{symbol}" if symbol.startswith("000") else f"sz{symbol}"
            if symbol == "000001":
                sina_sym = "sh000001"
            raw = ak.stock_zh_index_daily(symbol=sina_sym)
        else:
            raw = ak.stock_zh_a_daily(symbol=f"{prefix}{symbol}", adjust="qfq")
        return self._standardize(raw, start, end)

    def _fetch_netease(self, symbol: str, start: str, end: str) -> pd.DataFrame:
        # 沪市 0 + 代码，深市 1 + 代码
        code = ("0" if symbol.startswith(("5", "6", "9")) else "1") + symbol
        url = (
            "http://quotes.money.163.com/service/chddata.html"
            f"?code={code}&start={start}&end={end}"
            "&fields=TCLOSE;HIGH;LOW;TOPEN;VOTURNOVER;VATURNOVER"
        )
        req = urllib.request.Request(url, headers=HTTP_HEADERS)
        with urllib.request.urlopen(req, timeout=20) as resp:
            content = resp.read()
        # 网易 CSV 为 GBK
        text = content.decode("gbk", errors="replace")
        raw = pd.read_csv(io.StringIO(text))
        rename = {
            "日期": "date",
            "开盘价": "open",
            "最高价": "high",
            "最低价": "low",
            "收盘价": "close",
            "成交量": "volume",
            "成交金额": "amount",
        }
        raw = raw.rename(columns=rename)
        return self._standardize(raw, start, end)

    def _standardize(self, raw: pd.DataFrame, start: str, end: str) -> pd.DataFrame:
        if raw is None or raw.empty:
            return pd.DataFrame()

        df = raw.rename(columns={c: COL_MAP.get(c, c) for c in raw.columns})
        # 位置兜底：部分源列名异常时
        if "close" not in df.columns and df.shape[1] >= 5:
            # 尝试按常见顺序猜测
            cols = list(df.columns)
            guess = {}
            for c in cols:
                cl = str(c).lower()
                if "date" in cl or "日期" in str(c):
                    guess[c] = "date"
            df = df.rename(columns=guess)

        keep = [c for c in ["date", "open", "high", "low", "close", "volume", "amount"] if c in df.columns]
        if "close" not in keep:
            return pd.DataFrame()
        df = df[keep].copy()
        df["date"] = pd.to_datetime(df["date"], errors="coerce")
        for c in ["open", "high", "low", "close", "volume", "amount"]:
            if c in df.columns:
                df[c] = pd.to_numeric(df[c], errors="coerce")
        df = df.dropna(subset=["date", "close"]).sort_values("date").reset_index(drop=True)
        start_ts = pd.to_datetime(f"{start[:4]}-{start[4:6]}-{start[6:8]}")
        end_ts = pd.to_datetime(f"{end[:4]}-{end[4:6]}-{end[6:8]}")
        mask = (df["date"] >= start_ts) & (df["date"] <= end_ts)
        return df.loc[mask].reset_index(drop=True)

    @staticmethod
    def _normalize(df: pd.DataFrame) -> pd.DataFrame:
        out = df.copy()
        if "date" in out.columns:
            out["date"] = pd.to_datetime(out["date"])
            out = out.sort_values("date").reset_index(drop=True)
        return out

    def get_index_daily(
        self, code: str = "000300", start: str | None = None, end: str | None = None
    ) -> pd.DataFrame:
        return self.get_daily(code, start=start, end=end)

    def list_popular_symbols(self) -> list[dict[str, str]]:
        return [
            {"symbol": "000001", "name": "平安银行"},
            {"symbol": "600519", "name": "贵州茅台"},
            {"symbol": "000858", "name": "五粮液"},
            {"symbol": "601318", "name": "中国平安"},
            {"symbol": "300750", "name": "宁德时代"},
            {"symbol": "002594", "name": "比亚迪"},
            {"symbol": "600036", "name": "招商银行"},
            {"symbol": "000300", "name": "沪深300"},
            {"symbol": "000905", "name": "中证500"},
            {"symbol": "399006", "name": "创业板指"},
        ]
