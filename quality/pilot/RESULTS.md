# 离线练习核对表

所有记录均为演示数据。下表列出程序应返回的结果，不能据此评估审稿质量。

| 检查 | 预期 |
| --- | --- |
| [车站登记](station/status.json) | 模拟读图清晰 2/2，图文匹配 2/2。未作投稿判断。核实外审 0，准点定义待核。 |
| [变更快照](station/snapshot.json) | 原样比对无变化。仅改 STN-E1 的定位时，重开 STN-01。 |
| [部分答卷](sample.json) | [结果](pilot_score.json)中 12 题明确作答、1 题待核、1 题缺答。 |
| [两份完整答卷](comparison/README.md) | A 有 1 个漏报、1 个误报。B 有 2 个漏报、1 个误报。 |

从项目根目录运行完整离线验证。

~~~sh
python -B quality/verify.py
~~~
