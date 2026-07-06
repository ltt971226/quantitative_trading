# 每日触发语（复制到 Cursor 对话即可）

配合 `@prompts/a-share-morning-report.md` 与本地数据使用。

---

## 生成晨报（推荐：先拉数据，使用 conda quant 环境）

```bash
bash scripts/run_morning_pipeline.sh
```

然后在 Cursor 中发送：

```
请按 @prompts/a-share-morning-report.md 生成今日 A 股策略晨报。

步骤：
1. 以 @reports/data/latest-market-data.md 为行情硬数据（禁止编造数字）
2. 联网补充政策新闻、隔夜美股/港股、人民币汇率、今日事件日历
3. 严格使用固定输出模板，填满所有章节
4. 保存到 reports/{今日日期}-morning-report.md
```

---

## 生成晨报（Automation 已跑过数据时）

```
@prompts/a-share-morning-report.md @reports/data/latest-market-data.md

数据已就绪，请生成今日晨报并保存到 reports/。
```

---

## 收盘复盘（可选，约 15:30 后）

```
请对照今日 A 股晨报的预测，复盘今日实际走势：

1. 哪些判断对了？哪些错了？
2. 偏差原因是什么？（数据、政策、情绪、外围）
3. 明日需要修正哪些假设？
4. 给出明日开盘前的初步关注点（3–5 条）

若今日有保存的晨报，请 @reports/ 下对应日期的文件一并参考。
```

---

## 快速版

```
bash scripts/run_morning_pipeline.sh
@prompts/a-share-morning-report.md @reports/data/latest-market-data.md 生成今日晨报
```
