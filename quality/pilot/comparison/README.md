# 同一题组的两份模拟答卷

[练习题](questions.json)与评分程序的公开题面相同。[答卷 A](A.md) 和 [答卷 B](B.md) 人为插入不同错误，供核对漏报与误报的分母。没有模型参加测试。

| 答卷 | 命中需改项 | 漏报 | 误报 | 正确保留 |
| --- | --- | --- | --- | --- |
| [A](A-score.json) | 7/8 | 1/8 | 1/6 | 5/6 |
| [B](B-score.json) | 6/8 | 2/8 | 1/6 | 5/6 |

在项目根目录重算分数。要做新的独立测试请另备未公开题目，不要把答卷和评分报告提供给评审者。

~~~sh
python -B quality/benchmark/benchmark.py score quality/pilot/comparison/A.json
python -B quality/benchmark/benchmark.py score quality/pilot/comparison/B.json
~~~
