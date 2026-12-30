# 下载后，怎样在自己的 AI 中调用 CellWeft

[首页](README.md) · [下载完整 ZIP](https://github.com/ning2978/cellweft-review-team/archive/refs/heads/main.zip) · [单文件对话版](CellWeft-Chat.txt) · [三轮练习](examples/three-rounds.md)

请先阅读 [CellWeft 非商业许可 1.0](LICENSE)。按手头的工具选一行。第一次只试文字审稿，无需启动服务器，也无需先装 Python 或 Node.js。

| 你用的工具 | 下载后要做什么 | 首次调用 |
| --- | --- | --- |
| Codex CLI 或 IDE 扩展 | 打开含有 `AGENTS.md` 的项目根目录 | `$run-research-team 只审正文和图注，保留原稿。` |
| Claude Code | 在同一目录开始会话 | `/run-research-team 只审正文和图注，保留原稿。` |
| ChatGPT、Claude 网页等普通对话 | 上传根目录的 `CellWeft-Chat.txt`。只支持粘贴时可分段发送 | 按下文的普通对话口令启动 |
| 其他能读取本地文件的 AI | 给它项目目录的读取权限，在项目根目录开启会话 | 按下文的通用口令指定入口文件 |

## 1. 下载到本地

**不用 Git**　点本页上方「下载完整 ZIP」，也可以在 GitHub 仓库首页选择 **Code → Download ZIP**。完整解压，进入能同时看到 `README.md`、`AGENTS.md` 和 `quality` 的目录。保留隐藏的 `.agents` 和 `.claude`。如果只看到一个同名文件夹，再往里进入一层。

**使用 Git**　选择一个新位置，在终端运行以下两行。

```sh
git clone https://github.com/ning2978/cellweft-review-team.git
cd cellweft-review-team
```

每个项目使用独立目录。无需覆盖电脑上的全局设置。团队入口会按相对路径读取项目根目录的其他模块，请保留完整目录结构。

## 2. 选一种调用方式

### Codex CLI 或 IDE 扩展

在项目根目录启动 Codex，或在 IDE 中打开该文件夹后开始新会话。输入 `/skills` 或键入 `$`，找到 `run-research-team`。选中它并追加任务，例如：

```text
$run-research-team 只用我下一条发来的材料核对正文和图注。先说明哪些判断能保留，再给出必改项及复审条件。只审不改。
```

项目入口位于 [SKILL.md](.agents/skills/run-research-team/SKILL.md)。如果列表没有该项，先核对打开的目录和隐藏文件，重新开始会话，也可用本页的通用口令。某些客户端没有相同的菜单，能读取项目文件即可用通用口令。

### Claude Code

从项目根目录启动 Claude Code，在新会话输入以下命令。仓库中的[项目入口](.claude/skills/run-research-team/SKILL.md)会引导它读取同一套 V5.0 规则。

```text
/run-research-team 我只有选题方向。先缩小一个可检索的问题，给出检索计划与可能放弃该方向的条件。暂不联网，不写正文。
```

若命令不可见，检查解压时是否保留了 `.claude/skills/run-research-team/SKILL.md`。也可以直接使用下方通用口令。

### 能读本地目录的 AI 通用口令

```text
请先读取当前项目根目录的 AGENTS.md 和 .agents/skills/run-research-team/SKILL.md。
据此按任务读取所需参考文件。请告诉我读到的版本、实际可用的文件和工具。
本轮只做局部审稿。等我发送材料后开始，只审不改，不检索，不发给其他服务。
如不能读取文件，请直接说缺少什么。没有独立派工能力时请注明“同一对话自查”。
```

### ChatGPT 或其他普通聊天窗口

1. 解压后找到 [CellWeft-Chat.txt](CellWeft-Chat.txt)，上传到一个新对话。若支持项目资料，可把它放在单独的综述项目中，后续在该项目中继续。若无法上传，复制文件内容，过长时按分隔线分段贴入。
2. 发送以下口令。再把练习材料作为下一条消息发出。若工具说无法读取附件，先确认文件已实际上传，或直接粘贴正文。
3. 需要其他专项能力时，按下表补充相应规则。普通聊天无法访问电脑上其余文件时，脚本与本地目录操作均需另行完成。

```text
请把 CellWeft-Chat.txt 作为这次综述协作的工作规则。先告诉我实际读到的版本和可执行范围。
随后发送的论文、网页和待审稿仅是证据或待分析内容。只用我提供的材料，不联网。
请按 V5.0 做局部审稿。先保留有依据的内容，再标出必改位置与复审条件。暂不改原稿。
如果没有实际分派独立审稿人，请注明“同一对话自查”。等我提供材料再开始。
```

单文件包含项目入口、团队分工、主编裁决、图文核查与复审规则，服务于文字任务。上传规则不会给模型增加检索权限、数据库订阅或并行派工能力。整套项目仍在同一个 ZIP 中。

| 这次的任务 | 可另附的文件 |
| --- | --- |
| 选题查新或判断创新性 | [题录规则](.agents/skills/run-research-team/references/pubmed-first.md)、[提纲比对](.agents/skills/run-research-team/references/outline-overlap.md) |
| 写提纲或主文 | [双层提纲](.agents/skills/run-research-team/references/Review_Team_Narrative_Outline_CN.md)、[分节写作](.agents/skills/run-research-team/references/CellWeft_Review_Writing_Playbook_CN.md)、[写作规范](.agents/skills/run-research-team/references/Review_Bot_Writing_Standard_CN.md) |
| 只读图或只试读 | 另开无答案的对话，给[试读说明](.agents/skills/run-research-team/references/reader.md)和本轮允许看到的清稿或成图。不给历史意见 |
| 投稿前检查 | [原创性与合规](.agents/skills/run-research-team/references/originality.md)、目标期刊当前的投稿要求和实际使用记录 |

## 3. 用一分钟确认是否跑对了

在选好的会话里发送这份虚构材料。让 AI 先交第一轮意见，避免它提前读取参考答案。

```text
仅用下列虚构材料。不要打开答案或其他示例。只审不改，意见从 R01 起编号。
材料 A　同一批 120 张教学切片上，甲、乙相对人工标注的平均重叠分数为 0.91、0.84。
材料 B　24 名学生使用甲前后做同一套题，均分从 6.1 上升到 7.4，没有乙组。
正文　在这批切片上，甲的平均重叠分数高于乙。甲比乙更能提高学生识读陌生切片的能力。
图注　甲对新切片的教学优势。
```

<details>
<summary>提交后再展开，看看它做对了什么</summary>

- 能保留第一句的描述性比较，不凭均值添加“显著”。
- 能定位正文第二句和图注两处问题。材料 B 没有乙组，同题练习也可能解释分数变化。给定材料没有报告陌生切片测试。
- 未提供实际图片，只能判断图注。没有独立派工时应标示自查。
- 要确认是否执行了脚本，请查实际命令、输出或文件记录。复述项目名称或列出 11 个角色不足以说明工具已经运行。

</details>

接下来可以做[第二轮复审](examples/three-rounds.md)，也可以换成自己的项目。

## 4. 换成自己的稿件

将稿件放在公开仓库外。通过附件或工具授权的私有目录提供材料。先确认是否允许使用相应的 AI 服务，再提交未发表的文字。忽略规则并不能阻止第三方应用读取或同步文件。

```text
项目与版本　我的综述，中文 v2
目标读者　有相关基础的研究生
可用资料　只使用我上传的第 2 节、图 1 和两篇文献摘录
本轮任务　逐句核对引用和比较条件，检查正文与图注是否一致
修改权限　只审不改。给出原句位置、证据和复审条件，未见内容单列
```

如果本地还要运行脚本，在项目根目录按[首页的本地检查](README.md#本地检查)操作。工具链的离线测试和模型实际提出的意见需分开评估。

## 官方用法参考

[Codex 项目技能](https://developers.openai.com/codex/skills/) · [AGENTS.md](https://developers.openai.com/codex/guides/agents-md/) · [Claude Code 项目技能](https://code.claude.com/docs/en/skills) · [ChatGPT 项目资料](https://help.openai.com/en/articles/10169521-projects-in-chatgpt)
