# CellWeft 离线绘图示例

打开 [gallery.html](gallery.html) 可以检索、勾选、导出单幅 SVG 或 PNG，也可以把所选图、组图与来源记录一起下载为 ZIP。无需联网。只看总览可打开 [sheet.svg](sheet.svg)。网页内嵌的是生成时的快照，修改磁盘文件不会同步改变网页。

这六幅图由 AI 辅助编写矢量代码生成，全部使用虚构编号。只演示对象、记录和计数之间的关系。投稿前请用实际证据重做，核对许可、期刊政策、作者确认和披露要求。索引中的 Project terms 指随本项目提供的条款，未另行授予第三方素材许可。若项目没有明确授权，公开使用前请向权利人确认。

| 要判断的问题 | 左图 | 右图 | 核图时检查 |
| --- | --- | --- | --- |
| 两次记录来自同一对象吗？ | demo-paired | demo-independent | 竖线仅连接同一对象。两组图没有配对线。 |
| 八次观察对应几个抽样单元？ | demo-nested | demo-single | 边框代表单元，圆点代表观察。分别有两个和八个单元。 |
| 两份清单合并后有几条唯一记录？ | demo-overlap | demo-disjoint | 左图 R4、R5 重复，合并后八条。右图十条。记录数不能直接代表独立研究数。 |

## 离线检索与验证

下面的命令在项目根目录执行。Node.js 18+ 和 Python 3.10+ 的检索与核验工具任选其一，无需安装额外软件包。

```sh
node .agents/skills/run-research-team/scripts/figure_assets.cjs check
node .agents/skills/run-research-team/scripts/figure_assets.cjs search 配对
node .agents/skills/run-research-team/scripts/figure_assets.cjs select demo-paired demo-independent
node .agents/skills/run-research-team/scripts/figure_assets.cjs credit demo-paired
```

```sh
python -X utf8 resources/CellWeft_Figure_Kit/library_tools.py check
python -X utf8 resources/CellWeft_Figure_Kit/library_tools.py search 抽样 --ids-only
python -X utf8 resources/CellWeft_Figure_Kit/library_tools.py select demo-single demo-nested
python -X utf8 resources/CellWeft_Figure_Kit/library_tools.py attribution --ids demo-overlap,demo-disjoint
```

两套工具先将 [索引](library/index.json) 的 SHA-256 与 [版本记录](../V2.lock.json) 比较。search 只查索引，check 核对全部入册 SVG，select 与 credit 复核选中的图，重复编号只输出一次。Python 的 attribution 与 credit 等效。select 的 JSON 结果可作为用图清单的起点，另补面板位置、改编过程、证据和人工检查结果。

校验范围不包括脚本、网页、CSV 或拼图。核对值无法证明来源或授权。遇到校验失败，请先与可信副本比较，检查换行符、文件版本与内容，避免直接修改版本记录。

## 重新组图

以下命令使用 Node.js，输出目录必须尚不存在。第一条用所选图合成一幅，省略编号将按索引顺序合成全套。源图均为 480 × 264，组内元素有唯一编号，文字可编辑。输出包括 sheet.svg、gallery.html、credits.txt 和按从左到右、从上到下排列的 sources.json。

```sh
node resources/CellWeft_Figure_Kit/assemble.cjs figure-build demo-paired demo-independent
node resources/CellWeft_Figure_Kit/make_examples.cjs figure-rebuild
```

第二条从代码重建六个图、JSON 与 CSV 索引、版本记录，供核对与改编。若要更新整套示例，先在项目副本中审查重建结果，配套替换 library、asset_index.csv 与 V2.lock.json，运行 check，再重新生成图库和组图。保留旧版来源与图稿。装配脚本只适用于本组受信任的固定尺寸 SVG，不要直接装入不明来源的文件。
