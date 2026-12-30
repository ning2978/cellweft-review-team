# CellWeft Review Team

**V5.0 · 叙述性综述写作与复核工作流**

[CellWeft 非商业许可 1.0](LICENSE) · 允许非商业使用、修改和免费再分发。再分发时请保留版权声明及许可全文、标明修改并延续非商业条件。商用须事先另获书面授权。

**[下载完整 ZIP](https://github.com/ning2978/cellweft-review-team/archive/refs/heads/main.zip) · [安装与调用指南](INSTALL.md) · [普通对话单文件](CellWeft-Chat.txt)**

| 在哪里用 | 如何启动 |
| --- | --- |
| Codex CLI / IDE 扩展 | 打开解压后含 `AGENTS.md` 的根目录，输入 `$run-research-team 只审这段文字和图注。` |
| Claude Code | 在同一目录开始会话，输入 `/run-research-team 只审这段文字和图注。` |
| ChatGPT / 其他聊天工具 | 上传 `CellWeft-Chat.txt`，发送“按附件里的 CellWeft V5.0 规则，只审不改，等我发送材料。” |
| 其他本地 AI 工具 | 使用[通用口令](INSTALL.md#能读本地目录的-ai-通用口令)，让它先读取两个项目入口文件。 |

完整项目保留 `.agents` 和 `.claude` 隐藏目录。单文件适合文字审稿。首次试跑无需 Python、Node.js 或外部模型服务。

正文删掉了“教学效果更好”，图注里却还写着“教学优势”。谁能在复审时找到漏改的图注？

CellWeft 让主编、文献核查员、审稿人和读者各自回答不同的问题。证据指向具体段落或原图，正文、图注和审稿意见共用一个判断编号。收到新材料时，可以顺着编号找到哪些结论需要重查。

[启动说明](START.md) · [11 个岗位](.agents/skills/run-research-team/SKILL.md) · [三轮练习](examples/three-rounds.md) · [工作表](examples/worksheet.md) · [绘图示例](resources/CellWeft_Figure_Kit/README.md) · [版本说明](RELEASE.md)

## 第一次使用

按上表启动后，把下面的虚构材料贴入同一对话。普通对话模式仅使用已上传的规则。先试第一轮，再进入复审。

```text
按 CellWeft Review Team V5.0 做一次局部审稿。只审不改，只使用下面的虚构材料。
不要打开示例答案。给出保留意见、必改位置、证据与复审条件，从 R01 起编号。
只报告实际完成的核验。若由同一对话完成，明确写“同一对话自查”。

A 结果第 2 段　同一批 120 张教学切片上，甲、乙相对人工标注的平均重叠分数为 0.91、0.84。
B 结果第 1 段　24 名学生使用甲前后重复完成同一套题，均分从 6.1 上升到 7.4，没有乙组。

正文　在这批切片上，甲的平均重叠分数高于乙。甲比乙更能提高学生识读陌生切片的能力。
图注　甲对新切片的教学优势。
```

收到答复后，从[练习的第二轮](examples/three-rounds.md)继续。给出修订稿时保留原编号，让审稿人复查同一条异议。想读懂各项判断，可在练习末尾展开参考答案。

## 这 11 个岗位如何协作

完整科学会审中，主编汇总文献核查、数据核验和独立审稿的结果。其他岗位按任务加入。对一个段落的局部检查，通常只需要其中几项职责。

| 岗位 | 核心任务 | 可复核的交付 |
| --- | --- | --- |
| 01 主编兼执笔 | 确定读者问题，组织写作，裁决分歧 | 提纲、清稿、取舍理由 |
| 02 文献核查员 | 查原始研究、相近综述与反例 | 检索记录和证据线索 |
| 03 对照与数据核验员 | 核对比较组、分母、时点和原图 | 可定位的判断记录 |
| 04 独立审稿人 | 在看到主编取舍前独立提出反例 | 意见编号与复审条件 |
| 05 原创性与投稿合规审查员 | 核对重复表达、引用、期刊要求和披露 | 可定位的问题、需作者确认的事项 |
| 06 全文获取员 | 在授权范围内查找主文、图版与补件 | 版本、取得状态和缺件清单 |
| 07 科研绘图员 | 明确图意、实测量和示意成分 | 图源、图注、可编辑素材与来源 |
| 08 提纲比对员 | 分开判断与相近综述的重合程度和新增价值 | 逐节比对与增量判断 |
| 09 原文独立复核员 | 先读中性问题和原文，交出独立提取结果 | 可与另一份提取结果相互核对的记录 |
| 10 文献管理员 | 关联题录、文件、引用位置和版本 | 文献目录与去重结果 |
| 11 独立读者 | 首读清稿或成图，先复述后看作者说明 | 理解断点、读图误差与复测结果 |

能否真正并行派工取决于运行环境。只有获得独立回答，才能记录为独立核验。没有隔离条件时标为自查。外部模型审稿需要单独的服务、明确授权和可核对的回执。仓库不提供模型账户或外审通道。

## 看一个会改变结论的例子

![虚构案例，16 个计划车次中有 10 个登记时间，10 个有记录的车次中有 8 个准点](quality/pilot/station/panel.png)

如果只给读者看“8 个车次准点”，他会把分母当成 16 还是 10？未登记的 6 个车次会被当作晚点吗？请对照[三次修改](quality/pilot/station/history/notes.md)，看标题、计数和图注怎样共同限定结论。换成论文时，同样要区分所有入组对象和有随访结果的对象。

## 用自己的项目

| 手头材料 | 可以直接交给团队的任务 | 参考 |
| --- | --- | --- |
| 一个研究方向 | 查找最接近的综述，分别判断哪些问题重复、还有哪些值得写。 | [选题比对](.agents/skills/run-research-team/references/outline-overlap.md) |
| 一批题录 | 先核对检索数量和重复研究，再区分题录、全文、已核实用途。 | [文献覆盖](quality/coverage/README.md) · [文献管理](library/README.md) |
| 论文与关键判断 | 对同一出处做两份独立提取，收齐结果后再与我的原句核对。 | [原文审计](audit/README.md) |
| 提纲和几段正文 | 给我读者版和作者版提纲，试写最影响核心结论的一节。 | [双层提纲](.agents/skills/run-research-team/references/Review_Team_Narrative_Outline_CN.md) · [写作手册](.agents/skills/run-research-team/references/CellWeft_Review_Writing_Playbook_CN.md) |
| 改过的正文与图 | 用判断编号找出所有受影响位置，再请新读者先看图、后看图注。 | [图文联动](quality/README.md) · [绘图](.agents/skills/run-research-team/references/figures.md) |
| 旧审稿意见和新稿 | 按原编号复审，只重开证据或表述有实质改变的问题。 | [意见裁决](quality/arbitration/README.md) · [审改流程](.agents/skills/run-research-team/references/revision-cycle.md) |
| 一节讨论 | 提取可以检验的研究问题，允许零项。 | [交接练习](pilot/Run_CN.md) |

## 本地检查

在项目根目录运行，推荐 Python 3.12。绘图素材的命令使用 Node.js 18 或更新版本。若要另行扫描 PDF，请先按文献管理说明安装可选依赖 `pypdf`。以下命令无需配置 API 密钥或使用联网服务。若系统的 Python 命令名为 `python3`，请相应替换。

```sh
python -X utf8 -B quality/verify.py
python -X utf8 -B library/test_offline.py
python -X utf8 -B quality/coverage/screen.py report quality/coverage/demo/screening.csv --plan quality/coverage/demo/plan.json
python -X utf8 -B research/handoff.py pilot/record.json --brief PD-01
node .agents/skills/run-research-team/scripts/figure_assets.cjs check
```

题录演示的预期结果是合并后 3 条待筛、0 条已经纳入。研究问题演示只应显示问题材料，不能出现评估回执。测试结果用于确认工具的行为，学术结论和期刊要求需要作者逐项核实。

## 数据与使用边界

- 真实稿件、文献、作者资料和回执请保存在仓库之外。示例均为演示材料。提交前检查文件清单，避免把本地工作内容带入公开版本。
- 请勿将保密稿件、个人信息或受限论文贴进公开 Issue。反馈问题时，附上可复现的虚构材料、所用命令和预期结果即可。
- 联网检索会向相应文献服务提交检索式或标识符，请先确认可用范围。投稿、向外部模型发送稿件和联系第三方均须另有授权。
- 默认用于叙述性综述。系统综述、范围综述和荟萃分析请另行制定相应方法。作者负责原文、研究结论、实际 AI 使用披露和投稿决定。

[项目许可](LICENSE) · [方法参考](.agents/skills/run-research-team/references/methods.md) · [写作依据](.agents/skills/run-research-team/references/Review_Bot_Writing_Standard_CN.md)
