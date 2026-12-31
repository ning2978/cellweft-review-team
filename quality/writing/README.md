# 综述写作质控

**想检查一段文字？** 将这段话发给团队，说明目标读者，并注明“只审不改”或“另存修订稿”。第一次使用可先读[执行手册](CellWeft_Review_Writing_QC_CN.md)，在原[写作工作表](../../.agents/skills/run-research-team/templates/writing_notes.md)记录有影响的改动。只审时给最小建议。实际修订后按[复审流程](../../.agents/skills/run-research-team/references/revision-cycle.md)回查。必要时参照[读者试读](../../.agents/skills/run-research-team/references/reader.md)。

## 可选的本地检查

完整下载仓库后，在项目根目录运行。Python 3.10 以上，仅用标准库，命令只读输入，在终端显示可能含稿件片段的结果。无需将稿件传到第三方。

    python -B quality/writing/qc57.py scan draft.docx
    python -B quality/writing/qc57.py pair before.txt after.txt

第一条也接受 UTF-8 的 md 或 txt。纯文本用空行分段，L 是起始行。Word 的 P 是正文顶层段落序号，含空段，和页码无关。只取普通正文文本，跳过常见标题样式和参考文献标题后的内容。表格、脚注、文本框、图件及复杂域需人工核对。输入清稿，带修订痕迹的 Word 应先确认使用哪个版本。扫描提示常见套话、连续三个相同开头、连续设问和整段重复。平行比较可以保留。

第二条使用已人工对齐的同一处改写前后两个 UTF-8 纯文本片段，每段最多 4000 字符。它显示数字、常见单位、否定或程度、对照线索、图表号及部分引文标记的变化。不会自动对齐整篇稿件，可能漏掉组别调换、同数异义、缩写和隐含因果。数字包含年份和引文序号，可能误报。判断指向和证据范围须读原句。

## 可复现的小练习

先运行下面两条命令。在扫描结果中，核对第一个段落的两处提示是否都值得改。再比较两句，找出对照和语气怎样改变。仅供教学，不用于推定作者或论文质量。

    python -B quality/writing/qc57.py scan quality/writing/examples/draft.txt
    python -B quality/writing/qc57.py pair quality/writing/examples/before.txt quality/writing/examples/after.txt

第一段缺少明确的实验问题，第二段指出需要区分的两个终点。句对中的新版故意把未提醒组改成常规提醒组，改动时间并去掉可能性。没有原始证据支持时应退回。若只把“左组”和“右组”调换，工具可能没有提示，这种情况仍需人工复核。
