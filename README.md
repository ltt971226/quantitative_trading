# 量化交易工作台（QuantDesk）+ A 股策略晨报

本仓库包含：

1. **QuantDesk**：PyQt6 桌面量化工具（策略库、态势自适应选策略、数据挖掘、回测、国金 QMT 对接）
2. **A 股策略晨报**：原有的每日 Prompt + AkShare/Tushare 数据流水线

> **安全提示**：交易账号/密码只放在本地 `.env` 或 QMT 客户端中，不要写入代码、不要提交 Git、不要发到聊天记录。

## 工程结构

```
quantitative_trading/
├── qt_app/                         # QuantDesk 核心
│   ├── main.py                     # GUI 入口
│   ├── core/                       # 引擎、指标、事件总线
│   ├── data/                       # 行情获取、市场态势识别
│   ├── strategies/                 # 策略基类 / 注册表 / 自动选择 / 内置策略
│   ├── backtest/                   # 回测引擎与绩效指标
│   ├── mining/                     # 数据挖掘
│   ├── broker/                     # 模拟盘 + 国金 QMT(xtquant)
│   └── ui/                         # PyQt6 界面
├── config/                         # 全局配置（读 .env）
├── data/                           # 本地缓存 / 回测产物
├── prompts/                        # 晨报 Prompt
├── scripts/
│   ├── run_quantdesk.py            # 启动桌面端
│   ├── cli_backtest.py             # 无界面回测/对比
│   ├── fetch_market_data.py        # 晨报数据抓取
│   └── run_morning_pipeline.sh
├── reports/                        # 晨报输出
├── automations/                    # Cursor Automation
├── requirements.txt
└── .env.example
```

## QuantDesk 快速开始

### 1. 安装依赖（推荐清华源）

需要 **Python 3.10+**（base 若是 3.8 请用 conda 环境 `quant`）。

Windows PowerShell：

```powershell
powershell -ExecutionPolicy Bypass -File scripts/install_deps.ps1
copy .env.example .env
```

或手动：

```bash
conda activate quant
pip install -r requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple --trusted-host pypi.tuna.tsinghua.edu.cn
cp .env.example .env
```

### 2. 配置国金 QMT（可选，实盘/仿真）

1. 下载并安装国金 QMT 客户端，登录后在客户端内完成身份验证  
2. 编辑 `.env`：

```env
QMT_ACCOUNT_ID=你的资金账号
QMT_USERDATA_PATH=D:/国金QMT交易端/userdata_mini
QMT_SESSION_ID=123456
```

3. 保持 miniQMT 运行；Python 需能 `import xtquant`（随客户端/官方 SDK）  
4. **不要把交易密码写进 `.env` 或代码**——密码只在 QMT 客户端登录时使用

未配置或连接失败时，自动使用本地模拟盘。

### 3. 启动界面

```bash
python scripts/run_quantdesk.py
# 或
python -m qt_app.main
```

界面能力：

| 模块 | 功能 |
|------|------|
| 总览 | 行情图、市场态势、策略库一览 |
| 策略中心 | 浏览/选择策略说明 |
| 回测 | 自动策略回测、全策略夏普对比、权益曲线 |
| 数据挖掘 | 收益分布、因子 IC、波动/回撤洞察 |
| 交易/QMT | 账户与持仓（QMT 或模拟盘） |

### 4. 命令行回测

```bash
python scripts/cli_backtest.py --symbol 600519
python scripts/cli_backtest.py --symbol 600519 --compare
python scripts/cli_backtest.py --symbol 600519 --mine
python scripts/cli_backtest.py --symbol 600519 --strategy dual_ma
```

## 策略与自动选择

内置主流范式（趋势 / 突破 / 动量 / 均值回归 / 震荡 / 网格 / 波动），例如：

双均线、三均线、MACD、RSI、布林带、N 日突破、海龟、动量、KDJ、网格、Z-Score、波动率突破、ATR 跟踪止损、乖离率等。

`RegimeDetector` 用 ADX + 波动率 + 均线斜率识别：

- 上升/下降趋势 → 趋势与突破类  
- 震荡市 → 均值回归 / KDJ / 网格  
- 高波动 → ATR 止损 / 网格 / 布林带  

> 「搜集市场上所有策略」在工程上不可穷尽；本框架用注册表扩展，可不断新增策略类并挂到态势映射表。

## A 股策略晨报（原功能）

```bash
bash scripts/setup.sh
bash scripts/run_morning_pipeline.sh
```

详见下方原流程；Automation 配置见 [automations/SETUP.md](automations/SETUP.md)。

### 晨报数据源

| 来源 | 用途 | Token |
|------|------|-------|
| AkShare | 指数、涨跌家数、北向、板块等 | 否 |
| Tushare | 资金流、估值补充 | 可选 |
| 联网检索 | 政策新闻、外围市场 | — |

## 扩展自己的策略

1. 在 `qt_app/strategies/` 新建类，继承 `Strategy`，实现 `generate_signals`  
2. 用 `@get_registry().register` 注册  
3. 在 `selector.py` 的 `REGIME_STRATEGY_MAP` 中挂到对应市场态势  

## 免责声明

本工具仅供学习与研究，不构成投资建议。实盘交易有亏损风险，请先在模拟盘充分验证。
