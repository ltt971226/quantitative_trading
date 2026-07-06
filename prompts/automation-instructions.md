# Cursor Automation 专用指令

每个 A 股交易日 08:30 自动执行。请严格按以下步骤操作。

---

## 步骤 1：抓取行情数据（conda 环境 quant）

在项目根目录执行：

```bash
bash scripts/run_morning_pipeline.sh
```

若环境未配置：

```bash
bash scripts/setup.sh && bash scripts/run_morning_pipeline.sh
```

确认生成：

- `reports/data/latest-market-data.json`（含 indices / trend / valuation）
- `reports/data/latest-market-data.md`

## 步骤 2：读取 Prompt 与数据

必须引用：

- `@prompts/a-share-morning-report.md` — 分析框架与输出模板
- `@reports/data/latest-market-data.json` — 完整结构化数据（**第三章趋势必须用 `trend` 字段**）
- `@reports/data/latest-market-data.md` — 数据摘要

## 步骤 3：联网补充时事

本地数据无法覆盖的部分必须联网检索：

- 国内政策与监管、宏观数据日历
- 隔夜美股/港股、人民币汇率
- 涨跌家数、涨停跌停、板块涨跌（若本地 `market_breadth` / `sectors` 为空）
- 北向资金（若本地 `north_flow` 为空）
- 当日重要事件

## 步骤 4：生成完整晨报

按 `@prompts/a-share-morning-report.md` 固定模板生成**完整七章**晨报。

硬性要求：

- **第二章**：指数/融资数字以 `latest-market-data` 为准
- **第三章**：必须使用本地 `trend`（MA5/20/60、趋势、区间位置%）和 `valuation`（真实 PE、分位）的真实数值，禁止凭空定性
- **第四至五章**：新闻与外围标注来源；缺失字段写「暂无」，禁止编造
- 若今日 A 股休市：输出简短休市说明

## 步骤 5：保存输出

保存为：

```
reports/{YYYY-MM-DD}-morning-report.md
```

日期为**今日**（生成晨报的日期），复盘数据为昨日交易日。

---

## 失败处理

- 数据脚本失败：联网检索行情并标注「本地数据不可用」
- 部分字段缺失：写「暂无」
- 重大突发：在核心结论顶部加 🚨 紧急点评
