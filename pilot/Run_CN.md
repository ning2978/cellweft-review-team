# 从综述问题到研究初评

这份虚构的综述初筛记录里，第二名筛选者多找出了几条需要阅读全文的题录。怎样判断其中有符合纳入标准、原本会被遗漏的研究？

在项目根目录执行以下命令。先把第一条命令生成的材料交给独立评估者。收齐回答再看第二条命令的示范回执。

~~~sh
python -X utf8 research/handoff.py pilot/record.json --brief PD-01
python -X utf8 research/handoff.py pilot/record.json --report
python -X utf8 research/handoff.py pilot/no-candidate.json --report
~~~

演示回执标为自查。第三条命令给出一个无需新立项的例子。原始材料尚未取得时，应当优先补材料。独立评估和补充研究都需要实际执行，脚本仅负责信息分发前的整理和核对。
