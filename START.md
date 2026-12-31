# CellWeft Review Team V5.7

第一次使用请先按[安装与调用指南](INSTALL.md)选择相应工具。

**V5.7**　新任务从 [AGENTS.md](AGENTS.md) 开始。按任务选择[写作质控](quality/writing/README.md)、[选题比选](quality/selection/README.md)、[文献分层](quality/coverage/README.md)、[图文联动](quality/README.md)、[意见裁决](quality/arbitration/README.md)和[盲测](quality/benchmark/README.md)。用一句话即可启动，例如“按 V5.7 只审这张图和引图段，保留原稿，告诉我最可能的误读和最小改法。”

完整解压并保留隐藏目录。可运行 python -B quality/verify.py 自检。请把个人稿件放在公开仓库外。新任务优先读本轮实稿与台账。


团队共有 13 个岗位，由主编（Editor-in-Chief）负责团队内部最终裁决。接到选题、综述写作、审改、外审意见或投稿预审任务时，先读[主编裁决规则](.agents/skills/run-research-team/references/editor-in-chief.md)，再按[岗位分工](.agents/skills/run-research-team/SKILL.md)选择相应步骤。先判断稿件值得保留的观点，再定哪些意见需要行动。作者保有最终决定权。

优先保留有依据的作者观点和能改变读者选择的比较。主编将内外审意见分为必改、建议、可选、待核。必改需有位置、依据、后果和验收条件。允许拒绝固定删改比例、无依据的换题或纯风格要求。关键材料待核时局部收窄，辅助缺件不暂停其他工作。只审不改和限范围委托优先。

## 怎样启动

| 任务 | 可以直接说 | 本轮得到什么 |
|---|---|---|
| 反方调研 | 只请反方检查这个题，先给最强保留理由，再找可能推翻整篇价值的证据 | 最强异议、原文位置、影响范围、待核项与改判条件 |
| 选题比选 | 让决策员与反方分别评原题和备选题，由主编回应。允许本轮不立项，先不写稿 | 逐题取舍、补核顺序和立项建议 |
| 试读 | 以目标读者的身份只看这份引言或项目简介，先说你读出了什么 | 主问题、下一步预期、最早需要回读的原句 |
| 写作质控 | 这两段读起来很像，哪些句子值得保留？只审不改。 | 具体原句、重复或误读原因、最小改法 |
| 改后复核 | 用原判断编号 claim_id 对比两版，看看是否改变对照、数字、引文或语气 | 差异位置、核实依据与未决项 |
| 只审 | 核对这版和外审意见，由主编裁决，保留原稿 | 应保留的观点、必改依据、有取舍价值的建议及待核事项 |
| 审改 | 按最新版团队继续审改，保留旧版 | 实改稿、重点复审结果和未决项。单纯偏好不反复改 |
| 投稿前 | 核对这本期刊的规定和 AI 声明 | 按真实用途给简短文本，列出实际缺项与需作者确认的事项 |

[反方 Agent](INSTALL.md#单独调用反方-agent) · [读者 Agent](INSTALL.md#单独调用读者-agent) · [审改流程](.agents/skills/run-research-team/references/revision-cycle.md) · [研究评估](research/AGENTS.md) · [版本说明](RELEASE.md)

局部任务只执行相应步骤。稳定整稿可沿用已有跨模型流程，外送须有对应授权。外审未回、科学意见未核与稿件缺少正式披露分开记录。主编可以结束内部改写，作者保有终审权。


## 保留原有写作和试读流程

主编按[分节写作手册](.agents/skills/run-research-team/references/CellWeft_Review_Writing_Playbook_CN.md)选择本次任务。第 2 节列出三份 GitHub 写作文件和三份专业教程的实际用途。第 3 至 5 节分别用于组织证据、写各部分、核对实稿。可把[工作表](.agents/skills/run-research-team/templates/writing_notes.md)的相关字段直接并入本篇记录。无需安装第三方项目或逐项请作者填写。

- 从提纲写正文时先完成核心主题，按证据校正引言和结尾，再定稿摘要与题名。
- 已有实稿先顺读段落，检查关键判断对单一数据的依赖。摘要要能追到正文，正文的主要认识也要出现在摘要中。
- [读者试读](.agents/skills/run-research-team/references/reader.md)支持从清稿单独提取题名和摘要。首次试读只发主编核实过的清稿片段，不发内部记录。主体和结论分开发，先收判断再给结尾。

## 先分清各部分的任务，再判断证据支持什么

[写作与会审规范](.agents/skills/run-research-team/references/Review_Bot_Writing_Standard_CN.md)第 2 节说明各部分的写法，第 5 节说明如何取舍证据，第 9 节列出期刊教程和 GitHub 参考文件。提纲、写作和审稿共用这些标准。实际稿件与判断按课题分别保存。

- “先只审摘要。告诉我读者会怎样理解全篇，哪些细节应移到正文。保留原稿。”
- “检查主要判断，说明证据为什么支持它，何种条件会改变判断。按意见改完后复审。”

## 写正文时先检查句子怎样接起来

起草、翻译和修订正文时，执笔人按[写作规范第 8 节](.agents/skills/run-research-team/references/Review_Bot_Writing_Standard_CN.md)核对句间与段间关系。读者给出值得回读的两个原句片段，跨段也适用。主编先找缺失前提、对象变化或无关证据，再选择前移、补充、删并或分段。只审不改时保留原稿。

可单独提出“只看这两段。请告诉我从哪两句之间开始读不顺，说明缺少的前提。先不改原稿。”

## 从读者试读开始

第 11 位成员是[读者 Agent](.agents/skills/cellweft-reader/SKILL.md)。在 Codex 输入 `$cellweft-reader`，在 Claude Code 输入 `/cellweft-reader`，普通对话可上传 `CellWeft-Chat.txt` 后说“只请读者 Agent 试读”。它可以单独试读综述，也可以从首次使用者的角度读项目简介。既有科学审稿、原文独立复核和文献管理继续单独运行。试读意见用[读者记录表](.agents/skills/run-research-team/templates/reader_log.csv)或现有审稿记录保存。读者不预先看主编设定的答案。

- “只请读者看引言和下一节的开头。先复述主问题，再告诉我从哪句话开始需要回读。保留原稿。”
- “用新读者试读这版正文，检查各子主题的背景够不够，结论是否回答开头的问题。按意见改稿后，再让没看过旧稿的读者复测。”


## 把同一流程用到自己的项目

- **完整审改**　按 CellWeft V5.7 的 AGENTS.md 启动。确认最新稿与论文范围，核对证据后另存修订稿。请用原异议复审正文和图表，列出尚未解决的问题。
- **只核原文**　把中性问题和原文发给两名独立核验者，收回各自的提取结果后再给稿件原句。无法独立时注明自查。保留原稿。
- **管理文献**　按本稿的文献清单去重、查收并关联引文和补件。先报告缺口，未经授权不联系他人或传出文件。

[文献库](library/README.md) · [原文复核](audit/README.md) · [图表与证据](quality/README.md) · [科研绘图](.agents/skills/run-research-team/references/figures.md) · [复审意见](quality/arbitration/README.md)

缺少联网或文件读写能力时，用现有材料进行有限检查。报告可读范围和未执行项目。团队不附带其他人的文献访问权限、AI 账户或自动化服务。
