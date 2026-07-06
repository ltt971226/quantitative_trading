#!/usr/bin/env bash
# 安装本地 cron：工作日 08:25 自动抓取行情数据（为 08:30 Cursor Agent 准备数据）
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
CRON_LINE="25 8 * * 1-5 cd $ROOT && bash scripts/run_morning_pipeline.sh >> $ROOT/logs/cron-pipeline.log 2>&1"

mkdir -p "$ROOT/logs"

# 检查是否已存在
if crontab -l 2>/dev/null | grep -qF "run_morning_pipeline.sh"; then
  echo "cron 已存在，跳过安装。"
  crontab -l | grep "run_morning_pipeline"
  exit 0
fi

# 追加 cron
(crontab -l 2>/dev/null || true; echo "$CRON_LINE") | crontab -

echo "已安装本地 cron（工作日 08:25 抓取数据）："
echo "  $CRON_LINE"
echo ""
echo "日志：$ROOT/logs/cron-pipeline.log"
echo "查看：crontab -l"
