# 文献覆盖与有效证据

在项目根目录用 Python 3.8 以上运行。示例均为合成记录。程序核对数量与登记状态，学术判断由核验员完成。

## 离线试跑

~~~sh
python -B quality/coverage/screen.py prepare quality/coverage/demo/plan.json --out screening.csv
python -B quality/coverage/screen.py report screening.csv --plan quality/coverage/demo/plan.json
python -B -m unittest discover -s quality/coverage
~~~

两条检索式各命中两条，交叉一条，合并后 3 条待筛。程序不覆盖已有筛选表。可直接用随附的 quality/coverage/demo/screening.csv 做只读测试。将报告输出保留为 JSON 便于追溯。

## 导入已有文件

复制 demo/plan.json 到项目资料目录。每条检索有唯一 id、原始检索式 term、命中数 count 和相对路径列表 files。文件仅取自本目录及子目录。支持 PubMed 原生 XML 或含 PMID、DOI、Title、Abstract 表头的 UTF-8 CSV / TSV，大小写不限，至少有一种标识。PubMed 记录填写 database 为 pubmed，并附原始 pmids 字符串数组供整集比对。按实际情况另存检索日期。单式出现重复、标识冲突、回收不全时先修正源清单。相同 PMID 或规范化 DOI 跨式合并，保留 queries。仅有题名或跨源标识不足的记录须另做人工身份核对。

## 分层登记

待筛表的前六列保留原样，建议以纯文本格式打开。以下列可由团队分批回填。

|列|填写规则|
|---|---|
|decision、reason|pending 待筛、include 纳入、exclude 排除。排除须说明理由。纳入时记录具体用途及关键反证。|
|kind、study_id|纳入时区分 primary 原研和 other 其他。按独立研究或队列分配 study_id，同源报告共用编号。未确定的留空，单列未分组篇数。多队列报告须另列明细，勿把本表的篇数直接当作研究数。|
|directions|纳入方向，多方向以竖线分开。各方向分别计数，不相加。|
|fulltext、audit|全文可读填 yes 或 no。用途状态为 pending、failed、verified。仅在全部登记用途已核清、全文可读时填 verified。|
|locator、claim_ids|原图、表、页或方法段及主张编号，核准时必填。逐项对应和部分核准另见项目判断表。|
|measured、acted、improved|只为用途已核准的原研逐列填写支持该判断的方向名，竖线分隔。分别记录验证测量准确性、实际改变行动、在可比对照下改善预设结局。彼此独立，未证实的留空。|

读结果先看 pending、excluded、included，再看 primary 和分方向统计。reports 表示报告篇数，known_studies 仅按已确认独立编号去重，unlinked_reports 为未判定同源关系的篇数。证据分层统计有直接依据的正向记录，不把空白解释为阴性证据。用 reason 和判断表另记阴性、无差异与反例。题录筛完仍需核查相邻综述、反例和核心原研全文，不能自动判断创新性。

## 仅在需要时联网检索

先离线编辑 search_plan.json。示例面向医学教育中的模拟教学，包含宽检、迁移与保持补检、偏倚与无差异结果补检。按任务补充同义词、时间范围和代表作追检，先检查是否能找回已知研究。计划中不写稿件内容或个人资料。运行以下命令才会向 NCBI 发送检索式、PMID、工具名和联系邮箱。邮箱替换成可用地址。不要同时运行多份收集程序。

~~~sh
python -B quality/coverage/pubmed_collect.py quality/coverage/search_plan.json --email address@example.org --out harvest
python -B quality/coverage/screen.py prepare harvest/plan.json --out review.csv
python -B quality/coverage/screen.py report review.csv --plan harvest/plan.json
~~~

不使用 API Key。每次请求间隔至少 0.4 秒，保留 ESearch 原始回执和 EFetch XML。单式超过 10,000 条会停止，按互补的出版日期区间等拆分后使用新目录重跑。检查翻译和任何警告，命中数量一致仅说明回收相符。仅完整核对后生成 plan.json。没有此文件时不得宣布已收齐。离线模拟测试不代表联网可用。

[NCBI E-utilities 参数与上限](https://www.ncbi.nlm.nih.gov/sites/books/NBK25499/) · [请求速率](https://ncbiinsights.ncbi.nlm.nih.gov/2018/08/14/release-plan-for-e-utility-api-keys/) · [NCBI 使用条件、版权与免责声明](https://www.ncbi.nlm.nih.gov/home/about/policies/)
