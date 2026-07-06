#!/usr/bin/env bash
# 一键检查环境 + 安装本地 cron + 输出 Cursor Automation 配置指引
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

echo "=========================================="
echo "  A股策略晨报 — 自动化环境检查"
echo "=========================================="
echo ""

# 1. Conda
# shellcheck disable=SC1091
source "$ROOT/scripts/env.sh"
if _find_conda >/dev/null 2>&1 && _conda_env_exists "$(_find_conda)"; then
  echo "[OK] conda 环境：$CONDA_ENV"
else
  echo "[!!] conda 环境 $CONDA_ENV 未找到，请运行： bash scripts/setup.sh"
fi

# 2. 测试数据抓取
echo ""
echo "测试数据抓取…"
if bash scripts/run_morning_pipeline.sh; then
  echo "[OK] 数据抓取成功"
else
  echo "[!!] 数据抓取失败，请检查网络与 conda 环境"
fi

# 3. 安装本地 cron
echo ""
echo "安装本地 cron（08:25 自动抓数据）…"
bash scripts/install_cron.sh

# 4. Git 检查
echo ""
if git rev-parse --git-dir >/dev/null 2>&1; then
  echo "[OK] Git 仓库已初始化"
  if git remote get-url origin >/dev/null 2>&1; then
    echo "[OK] 远程仓库：$(git remote get-url origin)"
  else
    echo "[!!] 未配置远程仓库 — Cursor Cloud Agent 需要 push 到 GitHub"
    echo "     执行：git remote add origin <你的仓库URL> && git push -u origin main"
  fi
else
  echo "[!!] 未初始化 Git — Cursor Cloud Agent 需要 Git 仓库"
  echo "     执行：git init && git add . && git commit -m 'init'"
fi

# 5. Cursor Automation 指引
echo ""
echo "=========================================="
echo "  下一步：配置 Cursor Automation"
echo "=========================================="
echo ""
echo "在 Cursor Agents 窗口中，发送以下消息："
echo ""
echo "  请帮我创建 Cursor Automation，"
echo "  使用 automations/a-share-morning-report.workflow.json 作为预填配置，"
echo "  关联本仓库，触发时间工作日 08:30。"
echo ""
echo "或手动在 Automations 编辑器创建："
echo "  名称：A股策略晨报"
echo "  触发：Cron 30 8 * * 1-5"
echo "  指令：@prompts/automation-instructions.md"
echo ""
echo "详细说明见：automations/SETUP.md"
echo "=========================================="
