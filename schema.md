# 统一题目格式（normalized JSONL）

每行一个 JSON 对象：

| 字段 | 类型 | 说明 |
| --- | --- | --- |
| subject | string | 科目，如 "西方经济学" |
| batch | string | 批次/来源名，如 "高鸿业-宏观-第12章" |
| prompt | string | 题干（必填） |
| material | string | 材料题的共用材料，可空 |
| options | string[] | 选项文本数组；主观题为空数组 |
| answer | string | 答案文本；主观题为参考答案 |
| answer_index | int | 客观题答案下标（0 起），主观题 -1 |
| analysis | string | 解析，可空 |

去重指纹 = normalize(prompt) + normalize(material) 前 100 字 + 题型（有选项 O / 无选项 S），
normalize = 小写 + 去空白与标点符号。同指纹视为同一题，导入时覆盖更新。
