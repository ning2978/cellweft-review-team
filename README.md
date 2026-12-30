# CellWeft Review Team V5.1

**用你自己的 AI 写叙述性综述，从选题、读文献到修改和复审。**

只有一个方向，怎么判断值不值得写？读了几十篇论文，怎样把它们组织成一条主线？写完初稿，读者能看懂你想解决的问题吗？

CellWeft 把这些工作分给选题决策员、反方、文献核查员、执笔人、独立读者和审稿人。你可以只请一个角色看一段文字，也可以让团队跟进整篇综述。**没有初稿也能开始。**

**[下载完整 ZIP](https://github.com/ning2978/cellweft-review-team/archive/refs/heads/main.zip) · [安装与调用指南](INSTALL.md) · [反方 Agent](#请反方-agent-检验选题) · [读者 Agent](#请读者-agent-试读)**

## 你写到哪一步了？

用聊天工具时，解压后把 **CellWeft-Chat.txt** 上传到新对话，告诉 AI “按附件里的 CellWeft 规则协作”，再选下面一项任务。使用 Codex 或 Claude Code 请看[启动命令](#怎么在自己的-ai-里用)。

| 你手头有什么 | 可以直接这样问 | 第一轮会得到什么 |
| --- | --- | --- |
| 只有一个方向 | 我想写关于【方向】的综述。帮我缩小问题，告诉我怎样查找最相近的综述。 | 候选题目、各自要回答的问题、检索式和需要带回的文献 |
| 有题目，担心写完也没新意 | 先请反方找出最值得保留的理由，再查什么证据会让我放弃这个题。 | 最强异议、原文位置、影响整篇还是局部、什么结果会改判 |
| 几个方向难取舍 | 让决策员和反方分别评每个题，再请主编比较。可以一个都不选。 | 值得先写的题、优先补查的材料，以及暂时放下其他题的理由 |
| 一批论文或题录 | 围绕【问题】给这些文献分组。找出结论不一致的地方，标出还得看哪些全文。 | 按问题整理的文献表、分歧和待核清单 |
| 文献读过了，提纲还很散 | 用这些材料拟一份中文提纲。每节回答什么问题？前一节为什么要接到下一节？ | 一份给读者看的目录，一份保留论点、出处与缺口的写作底稿 |
| 已有提纲和原文 | 先试写【章节】。比较研究之间的异同，标出每个关键判断依据的原文位置。 | 一节草稿、对应出处和证据尚不足的句子 |
| 第一版初稿 | 先请读者复述主线，再请审稿人检查关键判断。哪些句子需要补证据？先不改稿。 | 读者最先卡住的原句、值得保留的观点和待核实的判断 |
| 修订稿和上轮意见 | 请按原编号复审，核对正文、摘要和图表是否都改到位了。 | 每条意见的处理结果、仍未解决的问题及其位置 |

## 怎么在自己的 AI 里用？

**用 ChatGPT 或其他聊天工具**　[下载 ZIP](https://github.com/ning2978/cellweft-review-team/archive/refs/heads/main.zip) 并解压，在新对话上传根目录的 [CellWeft-Chat.txt](CellWeft-Chat.txt)。把下面的【方向】换成你的题目，或把第二行换成上表中的任务。

~~~text
请按附件中的 CellWeft Review Team V5.1 规则协助我。
我想写关于【方向】的叙述性综述，目前没有初稿。先帮我缩小问题，给出检索式和选文标准。
请说明实际核对了哪些材料，哪些还需要我提供。
~~~

如果 AI 不能联网，拿到检索式后可以自己检索，把题名和摘要带回来，请团队比较已有综述的覆盖范围。选定问题后，再补关键原文、定提纲、试写一节。未核对相近综述前，选题的新意仍待确认。

**用 Codex 或 Claude Code**　完整解压，保留隐藏目录 `.agents` 和 `.claude`。在能看到 `AGENTS.md` 的目录开始会话，在下面的命令后接上表中的任务。

| 工具 | 调用团队 | 单独请反方调研 | 单独请读者试读 |
| --- | --- | --- | --- |
| Codex CLI 或 IDE 扩展 | `$run-research-team` | `$cellweft-challenger` | `$cellweft-reader` |
| Claude Code | `/run-research-team` | `/cellweft-challenger` | `/cellweft-reader` |

其他能读本地文件的 AI 可以使用[通用口令](INSTALL.md#能读本地目录的-ai-通用口令)。首次文字任务无需安装 Python 或 Node.js。单文件提供文字协作规则，完整包还包含文献管理、图表与复审工具。检索、读取全文和并行分工取决于你的 AI 及访问权限。

## 请反方 Agent 检验选题

**如果删掉最精彩的一节，剩下的内容还值得写一篇综述吗？** 在投入写作前，给反方看题目、目标读者和可用文献，先别说你最喜欢哪个方向。

~~~text
只请反方 Agent 调研【选题】。先说这个题最值得保留的理由，再找最可能让我放弃整题的证据。
请标出原文位置，区分整篇问题和局部问题。什么证据能改变你的判断？没拿到的全文请标待核。先不写稿。
~~~

假设两篇论文都报告短信提醒后预约确认率提高。反方会查它们是否用了同一批人，还会问，研究记录的是“确认预约”还是“实际到场”？如果你想写的是到场率，两篇确认率报告还回答不了这个问题。

**需要选出下一篇综述时**，用团队命令加上“请平等比较原题和备选题。决策员与反方分开首评，主编逐题回应，允许本轮不立项”。主编会分开列出值得先写的题和优先补查的证据。无法隔离时注明自审。只请反方时不代你定级。

[反方调用方法](INSTALL.md#单独调用反方-agent) · [选题比较与淘汰条件](quality/selection/README.md)

## 请读者 Agent 试读

写完一段引言，先别告诉读者你想表达什么。只给它看引言，听听它读出了什么。这样更容易发现作者心里清楚、文中却少写了一步的地方。

在新对话中上传 `CellWeft-Chat.txt`，或用上表的读者命令。随后发送这段话和引言原文。

~~~text
请只做读者 Agent。你是一位刚接触这个方向的研究生。只看下面的引言，先不要改稿。
用自己的话说说这篇综述要回答什么，为什么值得读，下一节你希望看到什么。
如果有需要回读的地方，请引用最早卡住的两句，告诉我中间缺了什么。读得顺也请直说。
~~~

你也可以让它试读目录、摘要、图表或项目简介。试读项目简介时，它会说自己理解的用途、准备先做什么、预期拿到什么，以及哪一步让它犹豫。[查看读者用法](INSTALL.md#单独调用读者-agent)

读者负责反馈理解，科学审稿人另行核对证据。复测请换一位没看过旧稿的读者。无法分开上下文时，结果标为“同一对话自查”。

## 怎样从初稿走到复审？

1. **先看主线。** 读者复述核心问题，主编对照作者的写作意图，找出偏差最早出现的位置。
2. **再查依据。** 审稿人指出哪一句的比较、数字或推论需要复核。文献核查员回到原文，缺少全文就列出缺件。
3. **改完逐条复查。** 保留意见编号，对照新稿检查正文、摘要、图表有没有一起改到。作者决定最终取舍。

[更多任务口令](START.md) · [综述工作表](examples/worksheet.md) · [审改流程](.agents/skills/run-research-team/references/revision-cycle.md) · [版本说明](RELEASE.md)

<details>
<summary>查看团队的 13 个岗位和分工</summary>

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
| 11 [读者 Agent](.agents/skills/cellweft-reader/SKILL.md) | 首读稿件、图表或项目简介，先复述后看作者说明 | 理解断点、读图误差与复测结果 |
| 12 [选题决策 Agent](quality/selection/README.md) | 比较每个候选的整篇价值、证据、读者和后续投入 | 选题比较意见、补核顺序和改判条件 |
| 13 [反方 Agent](.agents/skills/cellweft-challenger/SKILL.md) | 逐题查找可能推翻整篇价值的证据 | 最强保留理由、异议及原文依据、改判条件 |

能否真正并行派工取决于运行环境。只有获得独立回答，才能记录为独立核验。没有隔离条件时标为自查。外部模型审稿需要单独的服务、明确授权和可核对的回执。仓库不提供模型账户或外审通道。

</details>

<details>
<summary>按任务查找手册和工具</summary>

- [选题比对](.agents/skills/run-research-team/references/outline-overlap.md) · [文献覆盖](quality/coverage/README.md) · [文献管理](library/README.md) · [原文核验](audit/README.md)
- [双层提纲](.agents/skills/run-research-team/references/Review_Team_Narrative_Outline_CN.md) · [分节写作](.agents/skills/run-research-team/references/CellWeft_Review_Writing_Playbook_CN.md) · [读者试读](.agents/skills/run-research-team/references/reader.md)
- [科研绘图](.agents/skills/run-research-team/references/figures.md) · [图文核查](quality/README.md) · [意见裁决](quality/arbitration/README.md) · [研究问题交接](pilot/Run_CN.md)

</details>

## 本地检查

<details>
<summary>仅在需要运行脚本时展开</summary>

在项目根目录运行，推荐 Python 3.12。绘图素材的命令使用 Node.js 18 或更新版本。若要另行扫描 PDF，请先按文献管理说明安装可选依赖 `pypdf`。以下命令无需配置 API 密钥或使用联网服务。若系统的 Python 命令名为 `python3`，请相应替换。

```sh
python -X utf8 -B quality/verify.py
python -X utf8 -B library/test_offline.py
python -X utf8 -B quality/coverage/screen.py report quality/coverage/demo/screening.csv --plan quality/coverage/demo/plan.json
python -X utf8 -B research/handoff.py pilot/record.json --brief PD-01
node .agents/skills/run-research-team/scripts/figure_assets.cjs check
```

题录演示的预期结果是合并后 3 条待筛、0 条已经纳入。研究问题演示只应显示问题材料，不能出现评估回执。测试结果用于确认工具的行为，学术结论和期刊要求需要作者逐项核实。

</details>

## 数据与使用边界

- 真实稿件、文献、作者资料和回执请保存在仓库之外。示例均为演示材料。提交前检查文件清单，避免把本地工作内容带入公开版本。
- 请勿将保密稿件、个人信息或受限论文贴进公开 Issue。反馈问题时，附上可复现的虚构材料、所用命令和预期结果即可。
- 联网检索会向相应文献服务提交检索式或标识符，请先确认可用范围。投稿、向外部模型发送稿件和联系第三方均须另有授权。
- 默认用于叙述性综述。系统综述、范围综述和荟萃分析请另行制定相应方法。作者负责原文、研究结论、实际 AI 使用披露和投稿决定。

[CellWeft 非商业许可 1.0](LICENSE) 允许非商业使用、修改和免费再分发。再分发时请保留版权和许可全文、标明修改并延续非商业条件。商用须事先另获书面授权。

[方法参考](.agents/skills/run-research-team/references/methods.md) · [写作依据](.agents/skills/run-research-team/references/Review_Bot_Writing_Standard_CN.md)
