#!/usr/bin/env node
// Compose verified examples. The included SVGs share dimensions and have unique group IDs.
'use strict';
const fs = require('node:fs');
const path = require('node:path');
const {get, select, search} = require('../../.agents/skills/run-research-team/scripts/figure_assets.cjs');

function sheet(items) {
  const cols = Math.min(2, items.length);
  const w = 480*cols, h = 264*Math.ceil(items.length / cols);
  const content = items.map(({svg}, i) =>
    svg.replace('<svg ', `<svg x="${i%cols*480}" y="${Math.floor(i/cols)*264}" `)).join('\n');
  return `<svg xmlns="http://www.w3.org/2000/svg" width="${w}" height="${h}" viewBox="0 0 ${w} ${h}">
<title>Study design and record counts</title>
<desc>Fictional examples. See sources.json for panel provenance in reading order.</desc>
<rect width="${w}" height="${h}" fill="white"/>
${content}</svg>\n`;
}
const [target,...ids] = process.argv.slice(2);
if (!target) throw Error('Supply a new output directory and optional IDs');
const manifest = select(ids.length ? ids : search().map(r => r.id));
const items = manifest.assets.map(r => ({...r, svg:get(r.id).data.toString('utf8')}));
const out = path.resolve(target);
fs.mkdirSync(out);
const write = (f,s) => fs.writeFileSync(path.join(out,f),s,{flag:'wx'});
write('sheet.svg',sheet(items));
write('sources.json',JSON.stringify(manifest,null,2)+'\n');
write('credits.txt',items.map(r=>r.attribution).join('\n')+'\n');
const page = fs.readFileSync(path.join(__dirname,'gallery.template'),'utf8');
write('gallery.html',page.replace('/*ITEMS*/', () => JSON.stringify(items).replaceAll('<','\\u003c'))
  .replace('/*SHEET*/', () => sheet.toString()));
console.log('Composed',items.length,'panels. Open gallery.html for local previews.');
