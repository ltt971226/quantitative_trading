#!/usr/bin/env bash
# 在 conda 环境 quant 中安装项目依赖
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

# shellcheck disable=SC1091
source "$ROOT/scripts/env.sh"

CONDA_BIN="$(_find_conda)" || {
  echo "错误：未找到 conda"
  exit 1
}

if ! _conda_env_exists "$CONDA_BIN"; then
  echo "创建 conda 环境：$CONDA_ENV"
  "$CONDA_BIN" create -n "$CONDA_ENV" python=3.11 -y
fi

echo "在 conda 环境「$CONDA_ENV」中安装依赖…"
"$CONDA_BIN" run -n "$CONDA_ENV" pip install -U pip
"$CONDA_BIN" run -n "$CONDA_ENV" pip install -r requirements.txt

if [[ ! -f ".env" ]]; then
  cp .env.example .env
  echo "已创建 .env，可选填入 TUSHARE_TOKEN"
fi

echo ""
echo "安装完成。运行： bash scripts/run_morning_pipeline.sh"
echo "（将自动使用 conda 环境：$CONDA_ENV）"
