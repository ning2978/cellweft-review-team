#!/usr/bin/env node
// Offline asset resolver. Node.js 18+, standard library only.
'use strict';
const fs = require('node:fs');
const path = require('node:path');
const digest = data => require('node:crypto').createHash('sha256').update(data).digest('hex');
const parent = fs.realpathSync(path.resolve(__dirname, '../../../../resources'));
const lock = JSON.parse(fs.readFileSync(path.join(parent, 'V2.lock.json'), 'utf8'));
if (!/^[A-Za-z0-9_-]+$/.test(lock.kit)) throw Error('Invalid kit path');

function local(base, name) {
  const file = fs.realpathSync(path.resolve(base, name));
  if (!file.startsWith(base + path.sep)) throw Error('Outside asset directory: ' + name);
  return file;
}

const root = local(parent, lock.kit + '/library');
const index = fs.readFileSync(local(root, 'index.json'));
if (digest(index) !== lock.index_sha256) throw Error('Index digest mismatch. Check the package version.');
const rows = JSON.parse(index);
const byId = new Map(rows.map(row => [row.id, row]));
if (!rows.length || rows.length !== lock.count || rows.length !== byId.size) {
  throw Error('Unexpected asset count or duplicate ID');
}

function get(id) {
  const r = byId.get(id);
  if (!r) throw Error('Unknown asset ID: ' + id);
  if (!r.author || !r.license || !r.attribution || !r.source) throw Error('Check credits: ' + id);
  const data = fs.readFileSync(local(root, r.file));
  if (digest(data) !== r.sha256) throw Error('Digest mismatch: ' + id);
  return {record: r, data};
}

function select(ids) {
  if (!ids.length) throw Error('Supply at least one asset ID');
  const assets = [...new Set(ids)].map(id => {
    const r = get(id).record;
    return {...r, project_file: path.posix.join('resources', lock.kit, 'library', r.file)};
  });
  return {kit: lock.kit, index_sha256: lock.index_sha256, assets};
}

function search(query = '') {
  const terms = query.toLowerCase().trim().split(/\s+/);
  return rows.filter(r => {
    const text = [r.id,r.zh,r.name,r.category,r.source,r.author,r.license,...(r.tags||[])].join(' ').toLowerCase();
    return terms.every(t => text.includes(t));
  });
}

function run(cmd, args) {
  if (cmd === 'check') {
    const {assets} = select([...byId.keys()]);
    console.log('Verified', assets.length, 'assets,', assets.filter(a => a.file.endsWith('.svg')).length, 'SVG');
  } else if (cmd === 'search') {
    for (const r of search(args.join(' '))) console.log([r.id,r.zh,r.author,r.license,r.file].join('\t'));
  } else if (cmd === 'select') {
    console.log(JSON.stringify(select(args), null, 2));
  } else if (cmd === 'credit') {
    console.log(select(args).assets.map(a => a.attribution).join('\n'));
  } else {
    throw Error('Commands: check | search <terms> | select <ids...> | credit <ids...>');
  }
}

if (require.main === module) {
  try { run(process.argv[2], process.argv.slice(3)); }
  catch (err) { console.error(err.message); process.exitCode = 1; }
}
module.exports = {get, select, search};
