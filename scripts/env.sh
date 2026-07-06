# Conda 环境名（可通过环境变量 CONDA_ENV 覆盖）
CONDA_ENV="${CONDA_ENV:-quant}"

_find_conda() {
  if command -v conda >/dev/null 2>&1; then
    echo "conda"
    return 0
  fi
  local candidates=(
    "$HOME/miniconda3/bin/conda"
    "$HOME/anaconda3/bin/conda"
    "$HOME/miniforge3/bin/conda"
    "/opt/conda/bin/conda"
  )
  for c in "${candidates[@]}"; do
    if [[ -x "$c" ]]; then
      echo "$c"
      return 0
    fi
  done
  return 1
}

_conda_env_exists() {
  local conda_bin="$1"
  "$conda_bin" env list | awk '{print $1}' | grep -qx "$CONDA_ENV"
}

# 在 conda quant 环境中执行命令
conda_run() {
  local conda_bin
  conda_bin="$(_find_conda)" || {
    echo "错误：未找到 conda。请先安装 conda 或创建环境： conda create -n $CONDA_ENV python=3.11" >&2
    return 1
  }
  if ! _conda_env_exists "$conda_bin"; then
    echo "错误：未找到 conda 环境「$CONDA_ENV」。请先执行： bash scripts/setup.sh" >&2
    return 1
  fi
  "$conda_bin" run -n "$CONDA_ENV" --no-capture-output "$@"
}

# 解析用于执行脚本的 Python 解释器
resolve_python() {
  local conda_bin
  if conda_bin="$(_find_conda)" && _conda_env_exists "$conda_bin"; then
    echo "$conda_bin run -n $CONDA_ENV python"
    return 0
  fi
  if [[ -x ".venv/bin/python" ]]; then
    echo ".venv/bin/python"
    return 0
  fi
  if python3 -c "import akshare" 2>/dev/null; then
    echo "python3"
    return 0
  fi
  return 1
}
