#!/usr/bin/env python3
"""无界面快速回测 / 策略对比。"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from qt_app.core.engine import TradingEngine


def main() -> int:
    parser = argparse.ArgumentParser(description="QuantDesk CLI 回测")
    parser.add_argument("--symbol", default="600519")
    parser.add_argument("--strategy", default=None, help="策略 ID，默认自动选择")
    parser.add_argument("--compare", action="store_true", help="对比全部策略")
    parser.add_argument("--mine", action="store_true", help="输出数据挖掘摘要")
    args = parser.parse_args()

    eng = TradingEngine()
    eng.load_bars(args.symbol)
    sel = eng.auto_select(args.symbol)
    print(f"态势: {sel.regime.regime.label_zh} | 推荐: {sel.primary_id}")
    print(sel.reason)

    if args.mine:
        report = eng.mine(args.symbol)
        print("\n[数据挖掘]")
        for k, v in report.summary.items():
            print(f"  {k}: {v}")
        for n in report.notes:
            print(f"  - {n}")

    if args.compare:
        df = eng.compare_strategies(args.symbol)
        print("\n[策略对比 Top]")
        print(df.head(10).to_string(index=False))
    else:
        result = eng.run_backtest(args.symbol, args.strategy)
        print("\n[回测结果]")
        for k, v in result.metrics.items():
            if isinstance(v, float):
                print(f"  {k}: {v:.4f}")
            else:
                print(f"  {k}: {v}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
