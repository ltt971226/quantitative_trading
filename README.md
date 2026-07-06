# A 股策略晨报

每日 A 股分析 Prompt + AkShare/Tushare 数据流水线 + Cursor Automation 配置。

## 项目结构

```
quantitative_trading/
├── prompts/
│   ├── a-share-morning-report.md   # 分析框架与输出模板
│   ├── automation-instructions.md  # Automation Agent 执行步骤
│   └── daily-trigger.md            # 手动触发语
├── scripts/
│   ├── fetch_market_data.py        # 数据抓取（AkShare + 可选 Tushare）
│   ├── setup.sh                    # 首次安装依赖
│   └── run_morning_pipeline.sh     # 一键运行
├── reports/
│   ├── data/                       # 行情 JSON/MD（脚本生成）
│   └── {日期}-morning-report.md    # 生成的晨报
├── automations/
│   └── a-share-morning-report.workflow.json  # Cursor Automation 预填
├── requirements.txt
└── .env.example                    # Tushare Token（可选）
```

## 快速开始

### 1. 安装依赖（conda 环境 quant）

```bash
cd /home/jim/self_code/quantitative_trading
bash scripts/setup.sh          # 自动创建/使用 conda 环境 quant 并安装依赖
cp .env.example .env           # 可选：填入 TUSHARE_TOKEN
```

或手动：

```bash
conda activate quant
pip install -r requirements.txt
```

### 2. 抓取数据（自动使用 conda quant 环境）

```bash
bash scripts/run_morning_pipeline.sh
```

### 3. 生成晨报

在 Cursor Agents 中：

```
@prompts/a-share-morning-report.md @reports/data/latest-market-data.md
请生成今日晨报，联网补充新闻，保存到 reports/
```

### 4. 配置定时 Automation

**一键本地配置（已可运行）：**

```bash
bash scripts/setup_automation.sh   # 检查环境 + 安装 08:25 cron 抓数据
```

**Cursor Automation（08:30 自动生成晨报）**：见 [automations/SETUP.md](automations/SETUP.md)

```
工作日 08:25  本地 cron → 抓行情数据
工作日 08:30  Cursor Automation → Agent 生成七章晨报
```

## 数据源

| 来源 | 用途 | 是否需要 Token |
|------|------|----------------|
| **AkShare** | 指数、涨跌家数、北向、板块、融资融券 | 否 |
| **Tushare** | 补充资金流、估值等 | 是（可选） |
| **联网检索** | 政策、新闻、外围市场 | — |

## 个性化

编辑 `prompts/a-share-morning-report.md` 末尾「个人偏好」区块。
