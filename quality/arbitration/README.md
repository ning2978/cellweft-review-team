# 审稿裁决与外部回执核对

在本目录的上一级运行，使用 Python 3.8 以上版本，无需安装依赖。

```sh
python -B arbitration/arbitrate.py arbitration/example.json
python -B -m unittest discover -s arbitration
```

示例是合成内审与一条待收外审，预期有 1 项必改、1 项误判、1 项待核、0 条有效外审。工具只读本地文件，向标准输出写 JSON。结构错误返回非零状态。运行成功仅表示生成报告，须查阅各回执的 gate 和各意见的 next_step。

## 填写与复审

复制示例。用 manuscript_id、version、scope、sha256 锁定同一批送审材料。每条回执单独转录实际返回值，不可用发件记录填补未返回的字段。保留原件与出处，勿录入密钥。每条意见保留来源回执号、原意见号 id 和原文。主编按 claim_id 与 issue_id 认定同一问题，先看 P0/P1。意见级别与是否采纳要分开判断。相同问题裁决有冲突时回看原件，不按票数裁决。

必改写具体后果和验收条件，待核注明缺什么、临时怎么写及重开条件。保留原文需说明理由，不把风格取舍算作误判。实改后在意见下添加以下 revision。by 关联原回执号，对照原始复审回执填写。实质改动另附新读者未获提示的复述。未实改时不要添加此字段。

```json
{"revision":{"version":"r2","before":"已缩短排队时间","after":"拟比较两种布局","material":true,"recheck":{"by":"R1","version":"r2","passed":true,"evidence":"复审回执第二段"},"reader":{"id":"new1","version":"r2","blind":true,"passed":true,"retelling":"图示是计划中的比较，未报告排队时间。"}}}
```

open 仅重开受影响项。pending 继续跟踪，缺核心证据时收窄主张。未采行的风格建议不阻断。计数按同一回执中的独立问题去重，独有采纳包括部分采纳，仅相对于本批合格回执。相互冲突的裁决暂不计数。无回执、隔离或待核不等于没有问题。

## 真实外审与测试分开

仅在真实项目设 case_type 为 live。使用 `--file 冻结稿文件路径` 按原始字节核验 SHA-256。保持每项任务独立，jobs 以回执号为键，值为发出前记录的 job_id、nonce、origin。真实外审用 external，合成通道测试用 probe。内审用 internal。state 可选 pending、received、error，未取得回执时 items 填空列表。

外部 received 回执须另记 job_id、nonce、provider、model、family、received_on、receipt_ref、authorization_ref、identity_ref。检查实际平台日志或提供方元数据后，把 identity_source 设为 platform_log 或 provider_metadata。授权、身份、非 GPT 家族及独立盲审核实后才可分别将 authorized、identity_verified、non_gpt_verified、blind_verified 设为 true。api_key_used 与 paid_extra 要有依据可填 false。任务号、随机值和回执出处不能重复。探针结果单列，不能用于正式稿绩效。

由人核验原始凭据和授权。程序无法独立证明来源真伪、科学成立、实际盲审或作者同意。身份不明、版本错配、未经授权等材料隔离保留，不计外审。若含实质质疑，由内部人员另行核对并按内审录入。不得以本轮可结束替代外审完成或投稿许可。
