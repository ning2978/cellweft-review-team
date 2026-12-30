# 练习 · 两句话为什么只保留一句

本目录是完全虚构的教学材料，含模拟记录，未组织真实独立复核。先自己阅读 [材料](source.md)，再对照 [两条判断](scope.csv) 和 [示范记录](audit.csv)。

在项目根目录运行下列命令。

~~~
python audit/check.py check audit/example/scope.csv audit/example/audit.csv
~~~

预期退出码为 1。P01 只描述同一批人同一套题的均值，记录齐全。P02 把两种工具和新题放进了同一句比较，材料没有提供这样的对照，表中也缺第二份独立记录。工具只检查填表状态，无法自动理解材料内容。

要练习独立提取，可执行第一条命令，再将对应的空白表 A.csv 或 B.csv 与 source.md 分别交给两个未见过答案的读者。不要把本页、原句、旧意见或另一份表一起发出。双方填完后执行第二条命令。

~~~
python audit/blind.py split audit/example/questions.csv runs/demo-read
python audit/blind.py compare audit/example/questions.csv runs/demo-read
~~~

第二条命令只显示文字差异。即使回答一致，仍须对照材料裁决。重做时换一个新的输出目录。
