#!/usr/bin/env node
// Rebuild a fresh set of fictional diagrams and a matching index, offline.
'use strict';
const fs = require('node:fs');
const path = require('node:path');
const sha256 = data => require('node:crypto').createHash('sha256').update(data).digest('hex');
const kit = 'CellWeft_Figure_Kit';
const palette = ['#173449', '#006864', '#9A461E', '#D5F3EF', '#FFEBDC'];
const [ink, teal, orange, mint, sand] = palette;
const seq = (n, draw) => Array.from({length: n}, (_, i) => draw(i)).join('\n');
const text = (x, y, value, size = 16, fill = ink, weight = 600, anchor = 'middle') =>
  `<text x="${x}" y="${y}" text-anchor="${anchor}" font-size="${size}" fill="${fill}" font-weight="${weight}">${value}</text>`;
const line = (x, y, x2, y2, stroke, width = 2) =>
  `<path d="M${x} ${y}L${x2} ${y2}" stroke="${stroke}" stroke-width="${width}" fill="none"/>`;
const box = (x, y, w, h, color, stroke = 'none', rx = 6) =>
  `<rect x="${x}" y="${y}" width="${w}" height="${h}" rx="${rx}" fill="${color}" stroke="${stroke}" stroke-width="2"/>`;
const group = (id, body) => `<g id="${id}">\n${body}\n</g>`;
const records = [];
const files = {};
function draw(code, zh, name, category, tags, note, body, summary) {
  const id = 'demo-' + code;
  const file = id + '.svg';
  const xml = `<svg xmlns="http://www.w3.org/2000/svg" width="480" height="264" viewBox="0 0 480 264" font-family="Arial, Helvetica, sans-serif">
<title>${name}</title>
<desc>${summary}. Fictional example.</desc>
<rect width="480" height="264" fill="#FFFFFF"/>
${group(id + '-heading', text(20, 34, name, 21, ink, 700, 'start') + text(460, 33, 'EXAMPLE', 13, teal, 700, 'end') + line(20, 50, 460, 50, '#D1DFE6', 1))}
${group(id + '-items', body)}
${group(id + '-summary', box(20, 207, 440, 42, '#EFF5F8') + text(240, 234, summary, 17))}
</svg>
`;
  files[file] = xml;
  records.push({id, file, zh, name, category, tags: tags.split(' '), note, format:'SVG',
    author:'CellWeft', source:'make_examples.cjs', license:'Project terms',
    attribution: `CellWeft · ${id} · ${name}. AI-assisted vector code, fictional example. Project terms apply.`,
    sha256:sha256(xml)});
}

for (const paired of [true, false]) {
  const row = (r, label) => {
    const y = 91 + r * 72;
    return text(20, y+6, label, 17, ink, 600, 'start') + seq(4, i => {
      const x = 144 + i*94;
      const unit = (r && !paired ? 'B' : 'A') + (i+1);
      return box(x-29,y-19,58,38,r ? sand : mint,r ? orange : teal,r ? 3 : 19) +
        text(x,y+6,unit,17,r ? orange : teal);
    });
  };
  const pairs = paired ? seq(4, i => line(144+i*94,110,144+i*94,144,ink)) : '';
  draw(paired ? 'paired' : 'independent', paired ? '同一对象重复测量' : '两组不同对象',
    paired ? 'Repeated measures' : 'Independent groups', 'design', 
    paired ? '配对 重复测量 设计 paired repeated' : '独立组 组间比较 设计 independent',
    paired ? '竖线连接同一对象的两次观察。四个对象共八条记录。' : '两组各四个不同对象。列对齐仅用于排版，不表示个体匹配。',
    pairs + row(0,paired ? 'Visit 1' : 'Group 1') + row(1,paired ? 'Visit 2' : 'Group 2'),
    paired ? '4 units · 2 visits each · 8 observations' : '8 distinct units · 1 observation each');
}

for (const nested of [true, false]) {
  const n = nested ? 2 : 8, width = 440/n;
  const units = seq(n, i => {
    const x = 20 + width*i;
    return box(x+3,79,width-6,100,'#F4F9FB','#95B2C0') +
      text(x+width/2,109,'U'+(i+1),16) +
      seq(8/n, j => {
        const cx = x + 27.5 + j*55;
        return `<circle cx="${cx}" cy="145" r="17" fill="${teal}"/>` +
          text(cx,151,1+i*(8/n)+j,16,'#FFFFFF');
      });
  });
  draw(nested ? 'nested' : 'single', nested ? '同一单元内多次观察' : '每个单元观察一次',
    nested ? 'Observations within units' : 'One observation per unit', 'sampling',
    nested ? '抽样 层级 嵌套 重复 观察 cluster nested' : '抽样 观察 单次 sampling unit',
    '边框表示抽样单元，圆点表示观察记录。仅凭数量不能判定统计独立性。', units,
    nested ? '2 units · 4 observations per unit' : '8 units · 1 observation per unit');
}

for (const shared of [true, false]) {
  const row = r => {
    const y = 91 + 72*r;
    return text(20,y+6,'List '+(r ? 'B' : 'A'),17,ink,600,'start') + seq(5, i => {
      const k = i + 1 + (r ? (shared ? 3 : 5) : 0);
      const repeated = shared && (k === 4 || k === 5);
      const x = 124 + i*76;
      return box(x-26,y-19,52,38,repeated ? sand : mint,repeated ? orange : teal,repeated ? 2 : 19) +
        text(x,y+6,'R'+k,16,repeated ? orange : teal);
    });
  };
  draw(shared ? 'overlap' : 'disjoint', shared ? '两表有重复记录' : '两表无重复记录',
    shared ? 'Two shared records' : 'No shared records', 'deduplication',
    shared ? '去重 交集 重叠 检索 overlap' : '去重 无交集 检索 disjoint',
    shared ? '方框中的 R4 和 R5 各出现两次。按记录编号合并后共八条。' : '两表的编号均不重复。按记录编号合并后共十条。',
    row(0) + row(1), shared ? '5 + 5 − 2 = 8 unique records' : '5 + 5 − 0 = 10 unique records');
}

if (require.main === module) {
  if (!process.argv[2]) throw Error('Supply a new output directory');
  const out = path.resolve(process.argv[2]);
  fs.mkdirSync(out); // Refuse to overwrite an existing directory.
  const lib = path.join(out, kit, 'library');
  fs.mkdirSync(lib, {recursive:true});
  for (const [file, xml] of Object.entries(files)) fs.writeFileSync(path.join(lib,file),xml);
  const index = JSON.stringify(records,null,2) + '\n';
  fs.writeFileSync(path.join(lib,'index.json'),index);
  const lock = {kit, index_sha256:sha256(index), count:records.length};
  fs.writeFileSync(path.join(out,'V2.lock.json'),JSON.stringify(lock,null,2) + '\n');
  const keys = Object.keys(records[0]);
  const csv = val => '"' + String(Array.isArray(val) ? val.join(' ') : val).replaceAll('"','""') + '"';
  const rows = records.map(r => keys.map(k => csv(r[k])).join(','));
  fs.writeFileSync(path.join(out,kit,'asset_index.csv'), '\uFEFF' + [keys.join(','), ...rows].join('\n') + '\n');
  console.log('Generated',records.length,'illustrations and index files.');
}
