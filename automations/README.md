# Cursor Automation 配置说明

工作日 **08:30（北京时间）** 自动运行 A 股晨报流水线。

## 前置条件

1. 将本仓库推送到 GitHub（Cloud Agent 需要访问代码）
2. 在 [Cloud Agents 控制台](https://cursor.com/dashboard?tab=cloud-agents) 开启 Cloud 计算
3. 数据脚本使用 **conda 环境 `quant`**（`bash scripts/run_morning_pipeline.sh` 自动调用）

## 方式 A：在 Agents 窗口一键导入（推荐）

1. 打开 Cursor **Agents 窗口**（Automation 功能需在此窗口使用）
2. 对 Agent 说：

   ```
   请帮我创建 Cursor Automation，使用 automations/a-share-morning-report.workflow.json 作为预填配置。
   触发时间：工作日 08:30。关联本仓库。
   ```

3. Agent 会打开 Automations 编辑器，你确认后保存即可

## 方式 B：手动在 Automations 编辑器创建

| 字段 | 值 |
|------|-----|
| **名称** | A股策略晨报 |
| **触发** | Cron：`30 8 * * 1-5`（周一至周五 08:30） |
| **仓库** | 选择 `quantitative_trading` 仓库 |
| **指令** | 复制 `prompts/automation-instructions.md` 全文，或引用该文件 |

### 指令摘要（可粘贴）

```
请严格执行 @prompts/automation-instructions.md：
1. bash scripts/run_morning_pipeline.sh
2. 读取 @prompts/a-share-morning-report.md 与 @reports/data/latest-market-data.md
3. 联网补充新闻与外围市场
4. 生成晨报并保存到 reports/{日期}-morning-report.md
```

## 本地 Cron 备选（不用 Cloud Agent）

```bash
chmod +x scripts/run_morning_pipeline.sh
crontab -e
```

添加（路径按实际修改）：

```
30 8 * * 1-5 cd /home/jim/self_code/quantitative_trading && bash scripts/run_morning_pipeline.sh >> /tmp/a-share-pipeline.log 2>&1
```

## 文件说明

| 文件 | 用途 |
|------|------|
| `a-share-morning-report.workflow.json` | Automation 预填配置 |
| `../prompts/automation-instructions.md` | Agent 逐步执行指令 |
| `../scripts/run_morning_pipeline.sh` | 数据抓取入口 |
| `../scripts/fetch_market_data.py` | AkShare/Tushare 实现 |

## Tushare 配置（可选）

1. 注册 [tushare.pro](https://tushare.pro) 获取 Token
2. `cp .env.example .env`
3. 编辑 `.env`：`TUSHARE_TOKEN=你的token`

未配置时仅使用 AkShare，不影响基本功能。
