#!/usr/bin/env bash
# 晨间流水线：抓取行情数据 → 输出到 reports/data/
# 默认使用 conda 环境：quant
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

# shellcheck disable=SC1091
source "$ROOT/scripts/env.sh"

if [[ ! -f ".env" ]] && [[ -f ".env.example" ]]; then
  cp .env.example .env
fi

echo "使用 conda 环境：$CONDA_ENV"
conda_run python scripts/fetch_market_data.py

echo ""
echo "数据已就绪，可在 Cursor 中引用："
echo "  @reports/data/latest-market-data.md"
echo "  @prompts/a-share-morning-report.md"
