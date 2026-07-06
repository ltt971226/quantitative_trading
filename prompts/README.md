# A 股策略晨报 Prompts

见项目根目录 [README.md](../README.md) 获取完整使用说明。

## 文件

| 文件 | 用途 |
|------|------|
| `a-share-morning-report.md` | 分析框架与输出模板 |
| `automation-instructions.md` | Cursor Automation 逐步指令 |
| `daily-trigger.md` | 手动/copy-paste 触发语 |

## 每日手动流程

```bash
bash scripts/run_morning_pipeline.sh
```

然后在 Cursor 引用 `@prompts/a-share-morning-report.md` + `@reports/data/latest-market-data.md` 生成晨报。

## 定时自动化

见 [automations/README.md](../automations/README.md)
