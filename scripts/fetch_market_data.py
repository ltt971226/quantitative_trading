#!/usr/bin/env python3
"""抓取 A 股晨间分析所需的结构化行情数据（AkShare 主源，Tushare 可选补充）。"""

from __future__ import annotations

import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Callable

import pandas as pd
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "reports" / "data"
ENV_FILE = ROOT / ".env"

INDEX_CODES = {
    "上证指数": "000001",
    "深证成指": "399001",
    "创业板指": "399006",
    "科创50": "000688",
    "沪深300": "000300",
    "中证500": "000905",
    "中证1000": "000852",
    "北证50": "899050",
}

INDEX_EM_SECID = {
    "上证指数": "1.000001",
    "深证成指": "0.399001",
    "创业板指": "0.399006",
    "科创50": "1.000688",
    "沪深300": "1.000300",
    "中证500": "1.000905",
    "中证1000": "1.000852",
    "北证50": "0.899050",
}

SINA_SYMBOLS = {
    "上证指数": "sh000001",
    "深证成指": "sz399001",
    "创业板指": "sz399006",
    "科创50": "sh000688",
    "沪深300": "sh000300",
    "中证500": "sh000905",
    "中证1000": "sh000852",
    "北证50": "bj899050",
}

HTTP_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    ),
    "Referer": "https://finance.sina.com.cn/",
}

# 东方财富接口在部分网络环境下易被断开，默认优先新浪
PREFER_EM = os.getenv("PREFER_EM", "0").strip() in {"1", "true", "yes"}


def _http_get_text(url: str, referer: str | None = None, retries: int = 3) -> str:
    headers = {**HTTP_HEADERS, "Referer": referer or HTTP_HEADERS["Referer"]}
    last_exc: Exception | None = None
    for attempt in range(retries):
        try:
            req = urllib.request.Request(url, headers=headers)
            with urllib.request.urlopen(req, timeout=20) as resp:
                return resp.read().decode("utf-8", errors="replace")
        except (urllib.error.URLError, TimeoutError) as exc:
            last_exc = exc
            if attempt < retries - 1:
                time.sleep(1.2 * (attempt + 1))
    raise last_exc  # type: ignore[misc]


def _http_get_json(url: str, retries: int = 4) -> Any:
    return json.loads(_http_get_text(url, referer="https://finance.eastmoney.com/", retries=retries))


def _fetch_indices_sina_direct(trade_date: str) -> list[dict]:
    symbols = ",".join(SINA_SYMBOLS.values())
    text = _http_get_text(f"https://hq.sinajs.cn/list={symbols}")
    rows: list[dict] = []
    for name, code in INDEX_CODES.items():
        sina_sym = SINA_SYMBOLS[name]
        m = re.search(rf'hq_str_{re.escape(sina_sym)}="([^"]*)"', text)
        if not m:
            continue
        parts = m.group(1).split(",")
        if len(parts) < 4:
            continue
        try:
            pre_close = float(parts[2])
            close = float(parts[3])
            pct = round((close / pre_close - 1) * 100, 2) if pre_close else None
        except ValueError:
            continue
        rows.append(
            {
                "名称": name,
                "代码": code,
                "日期": trade_date,
                "收盘": close,
                "涨跌幅": pct,
                "来源": "sina-direct",
            }
        )
    return rows


def _fetch_market_breadth_direct() -> dict:
    up = down = flat = limit_up = limit_down = total = 0
    page_size = 100
    # 按代码升序分页遍历全市场，避免按涨幅排序只取到单边样本
    for page in range(1, 80):
        url = (
            "https://push2.eastmoney.com/api/qt/clist/get?"
            f"pn={page}&pz={page_size}&po=0&np=1&fltt=2&invt=2&fid=f12&"
            "fs=m:0+t:6,m:0+t:80,m:1+t:2,m:1+t:23&fields=f3,f12,f14"
        )
        try:
            data = _http_get_json(url, retries=3)
        except Exception:
            break
        block = data.get("data") or {}
        diff = block.get("diff") or []
        if not diff:
            break
        for item in diff:
            try:
                pct = float(item.get("f3"))
            except (TypeError, ValueError):
                continue  # 停牌/无数据不计入
            total += 1
            if pct > 0:
                up += 1
            elif pct < 0:
                down += 1
            else:
                flat += 1
            if pct >= 9.8:
                limit_up += 1
            if pct <= -9.8:
                limit_down += 1
        # 到达总数则停止
        grand_total = block.get("total")
        if grand_total and total >= int(grand_total):
            break
        if len(diff) < page_size:
            break
    # 全市场应有数千只；样本过少视为不可靠，直接判为缺失
    if total < 1000:
        return {}
    return {
        "上涨家数": up,
        "下跌家数": down,
        "平盘家数": flat,
        "涨停约数": limit_up,
        "跌停约数": limit_down,
        "合计": total,
    }


def _fetch_sectors_direct() -> dict:
    url = (
        "https://push2.eastmoney.com/api/qt/clist/get?"
        "pn=1&pz=100&po=1&np=1&fltt=2&invt=2&fid=f3&"
        "fs=m:90+t:2&fields=f3,f12,f14"
    )
    try:
        data = _http_get_json(url, retries=4)
    except Exception:
        return {}
    diff = (data.get("data") or {}).get("diff") or []
    if not diff:
        return {}

    def _norm(item: dict) -> dict:
        return {
            "板块名称": item.get("f14"),
            "代码": item.get("f12"),
            "涨跌幅": float(item.get("f3", 0)),
        }

    ranked = sorted(diff, key=lambda x: float(x.get("f3", 0)), reverse=True)
    return {
        "领涨行业": [_norm(x) for x in ranked[:10]],
        "领跌行业": [_norm(x) for x in ranked[-10:]],
    }


def _fetch_index_kline_direct(name: str, code: str, trade_date: str) -> dict | None:
    secid = INDEX_EM_SECID.get(name)
    if not secid:
        return None
    url = (
        "https://push2his.eastmoney.com/api/qt/stock/kline/get?"
        f"secid={secid}&fields1=f1,f2,f3,f4,f5,f6&"
        "fields2=f51,f52,f53,f54,f55,f56,f57,f58,f59,f60,f61&"
        "klt=101&fqt=1&end=20500101&lmt=3"
    )
    data = _http_get_json(url, retries=3)
    klines = (data.get("data") or {}).get("klines") or []
    if not klines:
        return None
    last = klines[-1].split(",")
    prev = klines[-2].split(",") if len(klines) > 1 else last
    close, prev_close = float(last[2]), float(prev[2])
    return {
        "名称": name,
        "代码": code,
        "日期": last[0] or trade_date,
        "收盘": close,
        "涨跌幅": round((close / prev_close - 1) * 100, 2) if prev_close else None,
        "来源": "eastmoney-kline",
    }


def _fetch_north_flow_direct(trade_date: str) -> dict:
    # 沪股通+深股通净买额，尝试多个报表名以适配接口变动
    report_names = ["RPT_MUTUAL_DEAL_HISTORY", "RPT_MUTUAL_MARKET_STA"]
    for report in report_names:
        url = (
            "https://datacenter-web.eastmoney.com/api/data/v1/get?"
            f"reportName={report}&columns=ALL&"
            "pageNumber=1&pageSize=10&sortTypes=-1&sortColumns=TRADE_DATE&source=WEB&client=WEB"
        )
        try:
            data = _http_get_json(url, retries=3)
        except Exception:
            continue
        items = (data.get("result") or {}).get("data") or []
        for item in items:
            td = str(item.get("TRADE_DATE", ""))[:10]
            net = (
                item.get("NET_BUY_AMT")
                or item.get("NORTH_NET_BUY_AMT")
                or item.get("MUTUAL_NETBUY_AMT")
            )
            if net is not None:
                try:
                    return {"日期": td or trade_date, "当日成交净买额_亿元": round(float(net), 2)}
                except (TypeError, ValueError):
                    continue
    return {}


def _fetch_margin_direct() -> dict:
    url = (
        "https://datacenter-web.eastmoney.com/api/data/v1/get?"
        "sortColumns=dim_date&sortTypes=-1&pageSize=2&pageNumber=1&"
        "reportName=RPTA_RZRQ_LSHJ&columns=ALL&source=WEB&client=WEB"
    )
    data = _http_get_json(url, retries=3)
    items = (data.get("result") or {}).get("data") or []
    if not items:
        return {}
    last = items[0]
    return {
        "日期": str(last.get("DIM_DATE", ""))[:10],
        "融资余额_亿元": round(float(last.get("RZYE", 0)) / 1e8, 2) if last.get("RZYE") else None,
        "融券余额_亿元": round(float(last.get("RQYE", 0)) / 1e8, 2) if last.get("RQYE") else None,
    }


def _parse_index_spot_df(spot: pd.DataFrame, trade_date: str) -> list[dict]:
    rows: list[dict] = []
    code_col = "代码" if "代码" in spot.columns else "symbol"
    for name, code in INDEX_CODES.items():
        match = spot[spot[code_col].astype(str).str.contains(code, na=False)]
        if match.empty:
            continue
        r = match.iloc[0]
        rows.append(
            {
                "名称": name,
                "代码": code,
                "日期": trade_date,
                "收盘": float(r.get("最新价", r.get("close", 0))),
                "涨跌幅": float(r.get("涨跌幅", r.get("changepercent", 0))),
            }
        )
    return rows


def _trend_label(close: float, ma: dict) -> str:
    ma20 = ma.get("MA20")
    ma60 = ma.get("MA60")
    if ma20 is None or ma60 is None:
        return "数据不足"
    if close > ma20 > ma60:
        return "多头排列(偏强)"
    if close < ma20 < ma60:
        return "空头排列(偏弱)"
    return "均线纠缠(震荡)"


def _compute_index_trend(name: str, code: str, hist: pd.DataFrame) -> dict | None:
    """基于日 K 历史计算多周期均线、支撑压力、区间位置。"""
    if hist is None or hist.empty or "close" not in hist.columns:
        return None
    h = hist.sort_values("date").reset_index(drop=True)
    closes = h["close"].astype(float)
    if len(closes) < 20:
        return None
    close = float(closes.iloc[-1])

    ma = {}
    for w in (5, 10, 20, 60, 120):
        if len(closes) >= w:
            ma[f"MA{w}"] = round(float(closes.tail(w).mean()), 2)

    def _window_stats(win: int) -> dict:
        seg = h.tail(win)
        hi = float(seg["high"].astype(float).max()) if "high" in seg else float(seg["close"].astype(float).max())
        lo = float(seg["low"].astype(float).min()) if "low" in seg else float(seg["close"].astype(float).min())
        chg = round((close / float(seg["close"].astype(float).iloc[0]) - 1) * 100, 2)
        pos = round((close - lo) / (hi - lo) * 100, 1) if hi > lo else None
        return {"最高": round(hi, 2), "最低": round(lo, 2), "区间涨跌%": chg, "区间位置%": pos}

    return {
        "名称": name,
        "代码": code,
        "最新收盘": round(close, 2),
        "均线": ma,
        "趋势": _trend_label(close, ma),
        "近5日": _window_stats(5),
        "近20日": _window_stats(20),
        "近60日": _window_stats(60) if len(closes) >= 60 else None,
    }


def _fetch_trends(ak, trade_date: str) -> dict:
    """采集主要宽基的多周期趋势结构（真实历史 K 线）。"""
    focus = ["上证指数", "深证成指", "创业板指", "科创50", "沪深300", "中证500", "中证1000"]
    trends: list[dict] = []
    for name in focus:
        code = INDEX_CODES[name]
        sina_sym = SINA_SYMBOLS.get(name)
        if not sina_sym:
            continue
        hist = _safe_call(f"{name}历史K(新浪)", ak.stock_zh_index_daily, symbol=sina_sym, retries=2)
        trend = _compute_index_trend(name, code, hist)
        if trend:
            trends.append(trend)
    return {"trade_date": trade_date, "trends": trends}


CSINDEX_TARGETS = {
    "沪深300": "000300",
    "中证500": "000905",
    "中证1000": "000852",
    "科创50": "000688",
    "上证50": "000016",
}


def _fetch_valuation(ak, trade_date: str) -> dict:
    """采集 A 股整体与主要指数的真实 PE 及历史分位。"""
    result: list[dict] = []

    # 1) A 股整体 PE-TTM + 10 年分位（乐咕，自带分位）
    if hasattr(ak, "stock_a_ttm_lyr"):
        df = _safe_call("A股整体PE-TTM", ak.stock_a_ttm_lyr, retries=1)
        if df is not None and not df.empty and "middlePETTM" in df.columns:
            last = df.iloc[-1]
            q10 = last.get("quantileInRecent10YearsMiddlePeTtm")
            result.append(
                {
                    "名称": "A股整体(PE-TTM中位)",
                    "PE": round(float(last["middlePETTM"]), 2),
                    "PE近10年分位%": round(float(q10) * 100, 1) if pd.notnull(q10) else None,
                    "日期": str(last.get("date", ""))[:10],
                }
            )

    # 2) 主要宽基真实 PE（中证官方口径，滚动市盈率）
    if hasattr(ak, "stock_zh_index_value_csindex"):
        for name, sym in CSINDEX_TARGETS.items():
            val = _safe_call(f"{name}估值(中证)", ak.stock_zh_index_value_csindex, symbol=sym, retries=1)
            if val is None or val.empty or "市盈率2" not in val.columns:
                continue
            val = val.sort_values("日期")
            last = val.iloc[-1]
            pe_roll = pd.to_numeric(pd.Series([last.get("市盈率2")]), errors="coerce").iloc[0]
            if pd.isna(pe_roll):
                continue
            entry = {
                "名称": name,
                "PE滚动": round(float(pe_roll), 2),
                "股息率%": round(float(last.get("股息率2")), 2) if pd.notnull(last.get("股息率2")) else None,
                "日期": str(last.get("日期", ""))[:10],
            }
            # 若返回足够历史，附带分位
            series = pd.to_numeric(val["市盈率2"], errors="coerce").dropna()
            if len(series) >= 30:
                entry["PE样本内分位%"] = round((series < float(pe_roll)).mean() * 100, 1)
                entry["样本区间"] = f"{str(val['日期'].iloc[0])[:10]}~{str(val['日期'].iloc[-1])[:10]}"
            result.append(entry)

    return {"trade_date": trade_date, "valuations": result}


def _safe_call(label: str, fn: Callable, *args, retries: int = 3, **kwargs) -> Any:
    last_exc: Exception | None = None
    for attempt in range(1, retries + 1):
        try:
            return fn(*args, **kwargs)
        except Exception as exc:  # noqa: BLE001
            last_exc = exc
            if attempt < retries:
                time.sleep(1.5 * attempt)
    print(f"[warn] {label} 失败: {last_exc}", file=sys.stderr)
    return None


def _df_records(df: pd.DataFrame | None, limit: int | None = None) -> list[dict]:
    if df is None or df.empty:
        return []
    out = df.copy()
    if limit is not None:
        out = out.head(limit) if limit > 0 else out.tail(abs(limit))
    out = out.where(pd.notnull(out), None)
    return json.loads(out.to_json(orient="records", force_ascii=False))


def _latest_trade_date(ak) -> str:
    cal = _safe_call("交易日历", ak.tool_trade_date_hist_sina)
    if cal is not None and not cal.empty:
        today = datetime.now().date()
        dates = pd.to_datetime(cal["trade_date"]).dt.date
        past = dates[dates <= today]
        if not past.empty:
            return past.max().strftime("%Y-%m-%d")
    return (datetime.now() - timedelta(days=1)).strftime("%Y-%m-%d")


def _fetch_indices_ak(ak, trade_date: str) -> dict:
    rows: list[dict] = []

    # 1) 新浪实时（单次请求，最快最稳）
    spot = _safe_call("指数实时(新浪)", ak.stock_zh_index_spot_sina, retries=2)
    if spot is not None and not spot.empty:
        rows = _parse_index_spot_df(spot, trade_date)

    # 2) 新浪直连批量
    if not rows:
        rows = _safe_call("指数(新浪直连)", lambda: _fetch_indices_sina_direct(trade_date), retries=2) or []

    # 3) 新浪日 K 逐只补充
    if len(rows) < 4:
        for name, code in INDEX_CODES.items():
            if any(r["名称"] == name for r in rows):
                continue
            sina_sym = SINA_SYMBOLS.get(name)
            if not sina_sym:
                continue
            hist = _safe_call(f"{name}日K(新浪)", ak.stock_zh_index_daily, symbol=sina_sym, retries=2)
            if hist is None or hist.empty:
                continue
            hist = hist.sort_values("date")
            last, prev = hist.iloc[-1], hist.iloc[-2] if len(hist) > 1 else hist.iloc[-1]
            close, prev_close = float(last["close"]), float(prev["close"])
            rows.append(
                {
                    "名称": name,
                    "代码": code,
                    "日期": str(last["date"])[:10],
                    "收盘": close,
                    "涨跌幅": round((close / prev_close - 1) * 100, 2) if prev_close else None,
                }
            )

    # 4) 东方财富（仅当显式开启 PREFER_EM=1）
    if PREFER_EM and len(rows) < 4:
        start = (datetime.strptime(trade_date, "%Y-%m-%d") - timedelta(days=30)).strftime("%Y%m%d")
        end = trade_date.replace("-", "")
        for name, code in INDEX_CODES.items():
            if any(r["名称"] == name for r in rows):
                continue
            hist = _safe_call(
                f"{name}历史(EM)",
                ak.index_zh_a_hist,
                symbol=code,
                period="daily",
                start_date=start,
                end_date=end,
                retries=2,
            )
            if hist is None or hist.empty:
                continue
            hist = hist.sort_values("日期")
            last, prev = hist.iloc[-1], hist.iloc[-2] if len(hist) > 1 else hist.iloc[-1]
            close, prev_close = float(last["收盘"]), float(prev["收盘"])
            rows.append(
                {
                    "名称": name,
                    "代码": code,
                    "日期": str(last["日期"])[:10],
                    "收盘": close,
                    "涨跌幅": round((close / prev_close - 1) * 100, 2) if prev_close else None,
                }
            )

    # 补缺（如北证50）：东方财富日 K 直连
    for name, code in INDEX_CODES.items():
        if any(r["名称"] == name for r in rows):
            continue
        row = _safe_call(f"{name}(K线直连)", lambda n=name, c=code: _fetch_index_kline_direct(n, c, trade_date), retries=2)
        if row:
            rows.append(row)

    return {"trade_date": trade_date, "indices": rows}


def _fetch_market_breadth(ak) -> dict:
    direct = _safe_call("涨跌家数(直连)", _fetch_market_breadth_direct, retries=1)
    if direct:
        return direct

    # push2 直连失败时，仅在显式开启 EM 时再试 akshare（同源，通常也会失败）
    if not PREFER_EM:
        return {}

    spot = _safe_call("A股实时行情(EM)", ak.stock_zh_a_spot_em, retries=2)
    if spot is None or spot.empty:
        return {}

    pct_col = "涨跌幅" if "涨跌幅" in spot.columns else None
    if pct_col is None:
        return {"note": "涨跌幅字段不可用"}

    up = int((spot[pct_col] > 0).sum())
    down = int((spot[pct_col] < 0).sum())
    flat = int((spot[pct_col] == 0).sum())
    limit_up = int((spot[pct_col] >= 9.8).sum())
    limit_down = int((spot[pct_col] <= -9.8).sum())

    return {
        "上涨家数": up,
        "下跌家数": down,
        "平盘家数": flat,
        "涨停约数": limit_up,
        "跌停约数": limit_down,
        "合计": int(len(spot)),
    }


def _fetch_north_flow(ak, trade_date: str) -> dict:
    direct = _safe_call("北向资金(直连)", lambda: _fetch_north_flow_direct(trade_date), retries=2)
    if direct:
        return direct

    flow = _safe_call("北向资金(AK)", ak.stock_hsgt_hist_em, symbol="北向资金", retries=2)
    if flow is None or flow.empty:
        return {}
    flow["日期"] = pd.to_datetime(flow["日期"]).dt.strftime("%Y-%m-%d")
    row = flow[flow["日期"] == trade_date]
    if row.empty:
        row = flow.tail(1)
    if row.empty:
        return {}
    r = row.iloc[-1]
    net = r.get("当日成交净买额")
    return {
        "日期": str(r.get("日期", trade_date)),
        "当日成交净买额_亿元": round(float(net), 2) if pd.notnull(net) else None,
        "买入成交额": float(r.get("买入成交额", 0)) if pd.notnull(r.get("买入成交额")) else None,
        "卖出成交额": float(r.get("卖出成交额", 0)) if pd.notnull(r.get("卖出成交额")) else None,
    }


def _fetch_sectors(ak) -> dict:
    direct = _safe_call("行业板块(直连)", _fetch_sectors_direct, retries=1)
    if direct:
        return direct

    if not PREFER_EM:
        return {}

    board = _safe_call("行业板块(EM)", ak.stock_board_industry_name_em, retries=2)
    if board is None or board.empty:
        return {}

    pct_col = "涨跌幅" if "涨跌幅" in board.columns else None
    if pct_col is None:
        return {"sectors": _df_records(board, 20)}

    top = board.sort_values(pct_col, ascending=False).head(10)
    bottom = board.sort_values(pct_col, ascending=True).head(10)
    return {
        "领涨行业": _df_records(top, 10),
        "领跌行业": _df_records(bottom, 10),
    }


def _fetch_margin(ak) -> dict:
    direct = _safe_call("融资融券(直连)", _fetch_margin_direct, retries=2)
    if direct:
        return direct

    sse = _safe_call("上交所融资融券", ak.stock_margin_sse, retries=2)
    szse = _safe_call("深交所融资融券", ak.stock_margin_szse, retries=2)
    result: dict[str, Any] = {}

    def _pick_latest(df: pd.DataFrame, date_candidates: list[str]) -> pd.Series | None:
        for col in date_candidates:
            if col in df.columns:
                sorted_df = df.sort_values(col)
                return sorted_df.iloc[-1]
        return df.iloc[-1]

    if sse is not None and not sse.empty:
        last = _pick_latest(sse, ["信用交易日期", "日期", "date"])
        if last is not None:
            bal = last.get("融资余额", last.get("rzye"))
            result["上交所"] = {
                "日期": str(last.get("信用交易日期", last.get("日期", "")))[:10],
                "融资余额_亿元": round(float(bal) / 1e8, 2)
                if pd.notnull(bal) and float(bal) > 1e6
                else float(bal)
                if pd.notnull(bal)
                else None,
            }
    if szse is not None and not szse.empty:
        last = _pick_latest(szse, ["信用交易日期", "日期", "date"])
        if last is not None:
            bal = last.get("融资余额", last.get("rzye"))
            result["深交所"] = {
                "日期": str(last.get("信用交易日期", last.get("日期", "")))[:10],
                "融资余额_亿元": round(float(bal) / 1e8, 2)
                if pd.notnull(bal) and float(bal) > 1e6
                else float(bal)
                if pd.notnull(bal)
                else None,
            }
    return result


def _fetch_tushare_extra(token: str, trade_date: str) -> dict:
    if not token:
        return {"enabled": False}

    import tushare as ts

    pro = ts.pro_api(token)
    td = trade_date.replace("-", "")
    extra: dict[str, Any] = {"enabled": True, "trade_date": trade_date}

    daily_basic = _safe_call(
        "tushare daily_basic",
        pro.daily_basic,
        trade_date=td,
        fields="ts_code,close,turnover_rate,pe,pb",
    )
    if daily_basic is not None and not daily_basic.empty:
        extra["daily_basic_sample"] = _df_records(daily_basic, 5)

    moneyflow_hsgt = _safe_call("tushare moneyflow_hsgt", pro.moneyflow_hsgt, trade_date=td)
    if moneyflow_hsgt is not None and not moneyflow_hsgt.empty:
        extra["moneyflow_hsgt"] = _df_records(moneyflow_hsgt)

    return extra


def _render_markdown(payload: dict) -> str:
    lines = [
        f"# A股行情数据摘要 | {payload.get('generated_at', '')}",
        "",
        f"- 数据交易日：**{payload.get('trade_date', '未知')}**",
        f"- 数据源：**{payload.get('data_source', 'akshare')}**",
        "",
        "## 主要指数",
        "",
        "| 指数 | 收盘 | 涨跌幅% |",
        "|------|------|---------|",
    ]
    for idx in payload.get("indices", {}).get("indices", []):
        lines.append(
            f"| {idx.get('名称', '')} | {idx.get('收盘', '')} | {idx.get('涨跌幅', '')} |"
        )

    breadth = payload.get("market_breadth", {})
    if breadth:
        lines.extend(
            [
                "",
                "## 市场广度",
                "",
                f"- 上涨：{breadth.get('上涨家数', '—')} / 下跌：{breadth.get('下跌家数', '—')} / 平盘：{breadth.get('平盘家数', '—')}",
                f"- 涨停约：{breadth.get('涨停约数', '—')} / 跌停约：{breadth.get('跌停约数', '—')}",
            ]
        )

    north = payload.get("north_flow", {})
    if north:
        net = north.get("当日成交净买额_亿元", north.get("当日成交净买额", "—"))
        lines.extend(
            [
                "",
                "## 北向资金",
                "",
                f"- 日期：{north.get('日期', '—')}",
                f"- 当日成交净买额：{net} 亿元",
            ]
        )

    sectors = payload.get("sectors", {})
    if sectors.get("领涨行业"):
        lines.extend(["", "## 领涨行业 TOP5", ""])
        for s in sectors["领涨行业"][:5]:
            name = s.get("板块名称") or s.get("名称") or "—"
            pct = s.get("涨跌幅", "—")
            lines.append(f"- {name}：{pct}%")

    if sectors.get("领跌行业"):
        lines.extend(["", "## 领跌行业 TOP5", ""])
        for s in sectors["领跌行业"][:5]:
            name = s.get("板块名称") or s.get("名称") or "—"
            pct = s.get("涨跌幅", "—")
            lines.append(f"- {name}：{pct}%")

    margin = payload.get("margin", {})
    if margin:
        lines.extend(["", "## 融资融券", ""])
        if margin.get("融资余额_亿元") is not None:
            lines.append(f"- 日期：{margin.get('日期', '—')}")
            lines.append(f"- 融资余额：{margin.get('融资余额_亿元', '—')} 亿元")
            lines.append(f"- 融券余额：{margin.get('融券余额_亿元', '—')} 亿元")
        else:
            for market, info in margin.items():
                bal = info.get("融资余额_亿元", info.get("融资余额", "—"))
                suffix = " 亿元" if info.get("融资余额_亿元") is not None else ""
                lines.append(f"- {market} 融资余额：{bal}{suffix}")

    trends = (payload.get("trend") or {}).get("trends") or []
    if trends:
        lines.extend(
            [
                "",
                "## 多周期趋势结构（真实历史K线）",
                "",
                "| 指数 | 收盘 | MA5 | MA20 | MA60 | 趋势 | 20日位置% | 60日区间 |",
                "|------|------|-----|------|------|------|-----------|----------|",
            ]
        )
        for t in trends:
            ma = t.get("均线", {})
            w20 = t.get("近20日") or {}
            w60 = t.get("近60日") or {}
            rng60 = f"{w60.get('最低', '—')}~{w60.get('最高', '—')}" if w60 else "—"
            lines.append(
                f"| {t.get('名称')} | {t.get('最新收盘', '—')} | {ma.get('MA5', '—')} | "
                f"{ma.get('MA20', '—')} | {ma.get('MA60', '—')} | {t.get('趋势', '—')} | "
                f"{w20.get('区间位置%', '—')} | {rng60} |"
            )

    vals = (payload.get("valuation") or {}).get("valuations") or []
    if vals:
        lines.extend(
            [
                "",
                "## 估值（真实 PE 与分位）",
                "",
                "| 标的 | PE | 分位% | 股息率% | 日期 |",
                "|------|-----|-------|---------|------|",
            ]
        )
        for v in vals:
            pe = v.get("PE", v.get("PE滚动", "—"))
            pct = v.get("PE近10年分位%", v.get("PE样本内分位%", "—"))
            div = v.get("股息率%", "—")
            lines.append(
                f"| {v.get('名称')} | {pe} | {pct} | {div} | {v.get('日期', '—')} |"
            )

    lines.extend(
        [
            "",
            "---",
            "完整 JSON 见同目录 `latest-market-data.json`",
        ]
    )
    return "\n".join(lines)


def fetch_all() -> dict:
    import akshare as ak

    load_dotenv(ENV_FILE)
    token = os.getenv("TUSHARE_TOKEN", "").strip()

    trade_date = _latest_trade_date(ak)
    generated_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    payload: dict[str, Any] = {
        "generated_at": generated_at,
        "trade_date": trade_date,
        "data_source": "sina+direct" + ("+akshare" if PREFER_EM else "") + ("+tushare" if token else ""),
        "indices": _fetch_indices_ak(ak, trade_date),
        "market_breadth": _fetch_market_breadth(ak),
        "north_flow": _fetch_north_flow(ak, trade_date),
        "sectors": _fetch_sectors(ak),
        "margin": _fetch_margin(ak),
        "trend": _fetch_trends(ak, trade_date),
        "valuation": _fetch_valuation(ak, trade_date),
        "tushare": _fetch_tushare_extra(token, trade_date),
    }
    return payload


def save_payload(payload: dict) -> tuple[Path, Path]:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    date_str = payload.get("trade_date", datetime.now().strftime("%Y-%m-%d"))

    json_path = DATA_DIR / f"{date_str}-market-data.json"
    md_path = DATA_DIR / f"{date_str}-market-data.md"
    latest_json = DATA_DIR / "latest-market-data.json"
    latest_md = DATA_DIR / "latest-market-data.md"

    json_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    md_path.write_text(_render_markdown(payload), encoding="utf-8")
    latest_json.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    latest_md.write_text(_render_markdown(payload), encoding="utf-8")

    return json_path, md_path


def main() -> int:
    print("正在抓取 A 股行情数据（优先新浪，EM 接口可选）…")
    payload = fetch_all()
    json_path, md_path = save_payload(payload)
    n = len(payload.get("indices", {}).get("indices", []))
    print(f"已保存 JSON: {json_path}")
    print(f"已保存摘要: {md_path}")
    print(f"交易日: {payload.get('trade_date')} | 指数: {n} 个", end="")
    b = payload.get("market_breadth") or {}
    s = payload.get("sectors") or {}
    tr = (payload.get("trend") or {}).get("trends") or []
    va = (payload.get("valuation") or {}).get("valuations") or []
    print(
        f" | 涨跌家数: {'有' if b.get('合计') else '无'} | 板块: {'有' if s.get('领涨行业') else '无'}"
        f" | 趋势: {len(tr)} 个 | 估值: {len(va)} 个"
    )
    if n == 0:
        print("[error] 未获取到任何指数数据，请检查网络", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
