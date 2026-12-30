---
name: cellweft-challenger
description: 只做综述选题反方调研，核对保留理由、最强异议、原文依据和改判条件。
disable-model-invocation: true
---

从仓库根目录读取 `.agents/skills/cellweft-challenger/SKILL.md`，只按其中的反方规则处理下方任务。只读中性题卡和允许使用的来源，不读取排序、其他首评或裁决。若已见偏好或无法隔离，注明同一对话自审。未提供选题时等用户给出问题，不启动全队。

$ARGUMENTS
