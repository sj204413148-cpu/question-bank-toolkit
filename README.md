# question-bank-toolkit · 题库导入清洗工具链

把杂乱来源的题库（各家 App 导出、Anki 牌组、网页抓取、Excel/CSV）整理成可长期维护的题库：
**多格式题源 → 统一 JSONL → 校验报告 → 指纹去重导入**，导入可重复执行、自动对账，不产生重复题。

这套工具链支撑了自建刷题站「考了么」的一次全量整理：**29,157 道自建题 / 237 个批次**完成导入与独立对账，
其中 31 道错误题被定位修正；导入器在生产环境以同指纹覆盖更新的方式运行，从未产生重复题。

## 流水线

```
原始题源 (.json/.jsonl/.csv, 中英文字段名均可)
   │  normalize.py   字段别名映射、选项清洗、字母答案→下标解析
   ▼
统一 JSONL (schema.md)
   │  validate.py    空题干/答案缺失报错、答案与选项不一致、重复指纹警告
   ▼
   │  dedup_import.py  按指纹 upsert 进 SQLite（batches → questions）
   ▼
题库 bank.db（可重复导入，insert/update 计数即对账结果）
```

## 快速开始

```bash
python normalize.py raw.csv bank.jsonl --subject 西方经济学 --batch 高鸿业-宏观
python validate.py bank.jsonl
python dedup_import.py bank.db bank.jsonl
# 再次运行同一条导入命令：全部计为 updated，总数不变 —— 幂等
```

示例数据在 `examples/sample.jsonl`（合成示例，无真实题目）。

## 设计要点

- **指纹去重**：题干 + 材料（归一化：小写、去空白与标点）+ 题型构成指纹；文本小改动（标点/空格）不产生新题。
- **答案双写校验**：答案文本与下标同时保存，校验器交叉核对，抓出"答案对但下标错"这类隐形错误。
- **先校验后导入**：硬错误（空题干、客观题无有效答案）直接拦截，不让脏数据进库。

## License

MIT
