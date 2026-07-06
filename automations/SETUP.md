# Cursor Automation 完整配置指南

## 架构（两层自动化）

```
08:25  本地 cron ──→ bash scripts/run_morning_pipeline.sh（抓数据到 reports/data/）
08:30  Cursor Automation ──→ Agent 读数据 + 联网 + 生成七章晨报到 reports/
```

本地 cron 负责**数据**（不依赖 Cloud），Cursor Automation 负责**分析成文**。

---

## 第一步：一键本地配置（已完成可跳过）

```bash
cd /home/jim/self_code/quantitative_trading
bash scripts/setup_automation.sh
```

这会：
- 检查 conda `quant` 环境
- 测试数据抓取
- 安装工作日 08:25 的本地 cron
- 检查 Git 状态

---

## 第二步：Git 仓库（Cloud Agent 必需）

Cursor Cloud Automation 需要代码在 GitHub 上：

```bash
cd /home/jim/self_code/quantitative_trading
git init
git add .
git commit -m "init: A股策略晨报自动化"
# 在 GitHub 创建仓库后：
git remote add origin https://github.com/<你的用户名>/quantitative_trading.git
git push -u origin main
```

---

## 第三步：开启 Cloud Agent

1. 打开 [Cloud Agents 控制台](https://cursor.com/dashboard?tab=cloud-agents)
2. 确认已开启 Cloud 计算

---

## 第四步：创建 Cursor Automation

### 方式 A：让 Agent 帮你导入（推荐）

在 **Cursor Agents 窗口**（不是普通 Chat）发送：

```
请帮我创建 Cursor Automation：
- 使用 automations/a-share-morning-report.workflow.json 作为预填配置
- 关联本仓库 quantitative_trading
- 触发：工作日 08:30（cron: 30 8 * * 1-5）
- 指令引用 @prompts/automation-instructions.md
```

确认后保存。

### 方式 B：手动创建

| 字段 | 值 |
|------|-----|
| **名称** | A股策略晨报 |
| **触发** | Cron：`30 8 * * 1-5` |
| **仓库** | `quantitative_trading`（选你的 GitHub 仓库） |
| **指令** | 粘贴 `prompts/automation-instructions.md` 全文，或引用该文件 |

---

## 第五步：验证

### 验证本地 cron

```bash
crontab -l                    # 应看到 08:25 的 pipeline 任务
tail -f logs/cron-pipeline.log  # 次日 08:25 后查看日志
```

### 验证 Cursor Automation

保存后等次日 08:30，或手动在 Automations 里点「Run now」测试。

预期产出：
- `reports/data/latest-market-data.json`（含 trend / valuation）
- `reports/{日期}-morning-report.md`（完整七章晨报）

---

## 文件说明

| 文件 | 用途 |
|------|------|
| `a-share-morning-report.workflow.json` | Automation 预填配置 |
| `../prompts/automation-instructions.md` | Agent 逐步执行指令 |
| `../scripts/run_morning_pipeline.sh` | 数据抓取（conda quant） |
| `../scripts/install_cron.sh` | 安装本地 08:25 cron |
| `../scripts/setup_automation.sh` | 一键检查 + 安装 |

---

## 常见问题

**Q：只有本地 cron，没有 Cursor Automation 可以吗？**
A：可以。08:25 会自动抓数据，你手动在 Cursor 发「生成今日晨报」即可。

**Q：Cloud Agent 连不上 conda？**
A：Cloud Agent 在云端运行，无法用你的本地 conda。云端会执行 `bash scripts/run_morning_pipeline.sh`，需在 `requirements.txt` 依赖下能跑（或 Cloud 环境预装 akshare）。若云端抓取失败，Agent 会联网补数据（见 automation-instructions 失败处理）。

**Q：想改触发时间？**
A：改 cron 表达式 `30 8 * * 1-5` 中 `30 8` 为目标时:分。
