# 综述与绘图共用记录

项目内运行，使用 Python 3.8 及以上。由主编调用对应模块。审一段就只处理该段及必要上下文。不必请作者逐项填表。跨项目不合并判断，未决项只影响关联段落或图件。

[写作质控](writing/README.md)适用于中英文起草与复审。记录误读位置和修订后是否改变原意，沿用已有的判断编号。可选的初筛工具使用 Python 3.10 或更新版本。

## 从虚构练习开始

- [选题与反方调研](selection/README.md) 用两道图书馆问题练习分开首评和主编逐题回应，核对待核状态与立项建议。

- [车站的两个分母](pilot/station/links.csv) 把正文、图注、SVG 元素和导出图连起来。16 个计划车次只有 10 个登记了时间，能否用所有计划车次计算准点率？对照[三版插图](pilot/station/history/notes.md)和[模拟回执](pilot/station/review.json)找出误读风险。
- [图书馆](pilot/library/ledger.json) 练习区分笔数、人数与问卷数。[博物馆](pilot/museum/ledger.json) 区分扫描次数、收听情况与计划中的比较。
- [文献收集与分层](coverage/README.md) 核对题录和研究口径。[内外审裁决](arbitration/README.md) 核对授权、版本、意见和复审条件。[判断练习](benchmark/README.md) 区分漏报和误报。

全部示例与答卷均为虚构。示范中的读者、核验员和回执字段用来测试分支，未进行真实外审或独立读图。新项目请清空示范评价，设置 review 和 consistency 为 unchecked，按实际来源重新登记。请把真实资料留在本地私有目录。

## 工作步骤

1. 复制相近示范的 ledger.json 到本项目新工作目录，替换示范判断和资料。按稿件设 project、version、scope。单列同一研究的数据来源。每条 evidence 保留 citation、locator、finding 和 status。核过原文使用 primary_checked，既有审读记录用 audit_only，仅摘要用 abstract，缺件用 pending，作者设想用 design。不同用途分开记录。若有源文件，可用 file_id 关联 files 中的 evidence 或 data。题录表的 record_id 也写入对应 evidence，供双向检查。
2. 给判断稳定的 claim_id，改章节号时保持编号，新问题另建编号。类型 observed 为原文观察，synthesis 为综合推断，design 为设计，hypothesis 为假说，audit 为内部记录。列出比较、固定条件、终点、不能推出的结论、重开条件及复核问题。每条至少指向一项依据与一处文字。
3. 资料路径相对 ledger.json 所在目录，限其内部。files 可用 text、table、legend、source、export、abstract、ga、data、evidence、supplement。location 填真实的章节或面板。文字可用 anchor 指定短原句，支持正文 DOCX、文本、表格文本和 SVG。PDF、位图按文件摘要定位，视觉核查另做。多处共用同一文件时可拆分节选以减小无关返工。
4. 先明确固定与变化项。指定图中 element，SVG 用唯一 id。记录图意、符号含义、误读风险和作者实际使用的工具及许可。输出图文摘要用 ga。新图 review 填 unchecked。先把导出图单独给没有预期答案的新读者，归档首述，再给图注和引图段。清楚用 clear，有关键误读用 misread，均须填写 reader、blind、first_read 和 read_hash，后者取该导出图的 SHA-256 小写值。改图后清旧回执，换读者。图文核验另写 consistency 为 matched、mismatch 或 unchecked，已查时填 reviewer 和 consistency_note。投稿用途 production 选 internal、pending 或 checked。最后一项须另记 policy_checked、author_check、export_check。不能因结构通过就代替作者确认。
5. 先检查再冻结。使用新文件名保存快照、导出表和答卷。证据变动后重新检查，diff 定位应重开的判断、源文件与文字。移动或删除也报旧位置。若整个 DOCX 变化，先标出所有受影响判断，再核实是否只改格式。无法核实之处保留待核。

~~~sh
python -B quality/ledger.py check quality/pilot/station/ledger.json
python -B quality/ledger.py where quality/pilot/station/ledger.json STN-01
python -B quality/ledger.py freeze quality/pilot/station/ledger.json old.json
python -B quality/ledger.py diff quality/pilot/station/ledger.json old.json
python -B quality/ledger.py export quality/pilot/station/ledger.json links.csv
python -B quality/project.py quality/pilot/station/ledger.json --review quality/pilot/station/review.json --frozen quality/pilot/station/panel.png
~~~

## 合并查看

project.py 可选同时提供 --review 审稿记录及 --frozen 同版送审文件，或 --plan 收集记录及 --screen 待筛表。意见、已核题录都检查判断编号。已核题录的 record_id 与证据表双向核对。输入仅为本地文件。缺一类资料时保持空值，不算成已完成。盲读清晰率与图文匹配率分别按登记的独立面板计算，未核面板单列。复审解决率按需改或已改的问题去重统计，未决冲突不得计入解决。人工复核分钟数在 editor_minutes 登记，未实测留 null。无样本的比例为 null。

## 比较版本

新旧流程使用同一份未泄题材料和同等可用信息，分开冻结答案再评分。保留各自误报、漏报、未判数与人工作业时间。未完成同条件对照，不能宣称较旧版提高了多少。优先处理高影响漏判，纯表述偏好不重开。将新出现的错误与正确反例成对加入下一版题组，旧答卷不可覆盖。
