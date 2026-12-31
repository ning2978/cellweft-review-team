---
name: run-research-team
description: 调用 CellWeft Review Team V5.7，处理叙述性综述的选题比选、反方调研、提纲、写作、写作质控、文献核验、图表、试读与复审。
disable-model-invocation: true
---

从本仓库根目录依次读取 `AGENTS.md` 与 `.agents/skills/run-research-team/SKILL.md`。它们包含共用的项目说明和岗位分工。后者是规则来源，无需再次调用命令。相对引用以被引用文件所在目录为基准，命令在项目根目录执行。

写作与会审按项目内的 quality/writing/CellWeft_Review_Writing_QC_CN.md 做写作质控。只审不改时保留原文。按本轮范围处理下面的任务。只使用实际可读和获准使用的资料。未收到任务时询问主题、材料和想要的交付物。没有独立上下文时注明同一对话自查。不要把未授权的稿件发给外部服务。未亲自执行的检索、独立审查、脚本或投稿不可报告为已完成。

$ARGUMENTS
