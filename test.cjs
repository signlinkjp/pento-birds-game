const fs = require('node:fs'), vm = require('node:vm'), path = require('node:path');

const context = vm.createContext({ console, window: {} });
for (const file of ['data.js', 'engine.js', 'pure.js', 'locales.js', 'progression.js', 'photo-credits.js', 'national-birds.js']) {
  vm.runInContext(fs.readFileSync(path.join(__dirname, file), 'utf8'), context);
}

let failures = [];
const expect = (label, ok, detail = '') => {
  if (!ok) failures.push(label + (detail ? ' — ' + detail : ''));
};

/* ---------- 1. every board generates, splits and solves ---------- */
const boardReport = vm.runInContext(`
(() => {
  let report = [], errors = [], ids = new Set();
  const fail = (what, id) => errors.push(what + ' ' + id);
  for (const v of BIRDS) {
    if (v.pure) throw Error('a bird row is marked pure: ' + v.id);
    for (let l = 0; l < 5; l++) {
      const s = makeStage(v, l);
      if (ids.has(s.id)) fail('duplicate id', s.id);
      ids.add(s.id);
      const pieces = s.parts.map(p => ({ cells: p.cells, at: p.at }));
      if (!connected(new Set(s.mask.keys()))) fail('mask', s.id);
      if (!s.parts.every(p => connected(new Set(p.cells.map(c => K(...c)))))) fail('part', s.id);
      if (!solved(s, pieces)) fail('reference placement', s.id);
      if (solved(s, startPieces(s))) fail('start state', s.id);
      const partial = pieces.map((p, i) => ({ ...p, at: i === 0 ? null : p.at }));
      if (solved(s, partial)) fail('partial solved', s.id);
      if (!valid(s, partial, 0, pieces[0].at)) fail('partial invalid', s.id);
      report.push([s.id, s.mask.size, s.parts.length]);
    }
  }
  const pureReport = [];
  for (const v of PURE_BIRDS) {
    const s = makePureStage(v);
    if (ids.has(s.id)) fail('duplicate id', s.id);
    ids.add(s.id);
    if (s.mask.size !== 60) fail('mask size', s.id);
    if (s.parts.length !== 12) fail('piece count', s.id);
    if (!s.parts.every(p => p.cells.length === 5)) fail('piece size', s.id);
    if (new Set(s.parts.map(p => p.name)).size !== 12) fail('piece names', s.id);
    if (s.w * s.h !== 60) fail('board box', s.id);
    if (!connected(new Set(s.mask.keys()))) fail('mask', s.id);
    const pieces = s.parts.map(p => ({ cells: p.cells, at: p.at }));
    if (!solved(s, pieces)) fail('reference placement', s.id);
    if (solved(s, startPieces(s))) fail('start state', s.id);
    pureReport.push(s.id + ' ' + s.w + 'x' + s.h);
  }
  return {
    birds: BIRDS.length,
    birdBoards: report.length,
    pureBoards: pureReport.length,
    boardCells: [Math.min(...report.map(r => r[1])), Math.max(...report.map(r => r[1]))],
    piecesPerBoard: [Math.min(...report.map(r => r[2])), Math.max(...report.map(r => r[2]))],
    pureDims: pureReport.map(r => r.split(' ')[1]),
    errors: errors.slice(0, 10),
    errorCount: errors.length
  };
})()
`, context);
console.log(JSON.stringify(boardReport));
expect('board errors', boardReport.errorCount === 0, boardReport.errors.join(', '));
expect('100 birds', boardReport.birds === 100);
expect('515 boards', boardReport.birdBoards + boardReport.pureBoards === 515);

/* ---------- 1b. every level stays inside the 15-piece ceiling ---------- */
const design = vm.runInContext(`
(() => {
  const out = { bands: PIECE_BANDS, max: 0, minPiece: 999, maxRatio: 0, perLevel: [], problems: [] };
  for (let l = 0; l < 5; l++) out.perLevel.push({ low: 99, high: 0 });
  for (const v of BIRDS) {
    for (let l = 0; l < 5; l++) {
      const s = makeStage(v, l), n = s.parts.length, cells = s.mask.size;
      out.max = Math.max(out.max, n);
      out.perLevel[l].low = Math.min(out.perLevel[l].low, n);
      out.perLevel[l].high = Math.max(out.perLevel[l].high, n);
      if (n !== pieceTarget(cells, l)) out.problems.push('target ' + s.id + ' ' + n);
      if (n < PIECE_BANDS[l][0] || n > PIECE_BANDS[l][1]) out.problems.push('band ' + s.id + ' ' + n);
      const average = cells / n;
      for (const p of s.parts) {
        out.minPiece = Math.min(out.minPiece, p.cells.length);
        out.maxRatio = Math.max(out.maxRatio, p.cells.length / average);
      }
    }
  }
  for (const v of PURE_BIRDS) out.max = Math.max(out.max, makePureStage(v).parts.length);
  return out;
})()
`, context);
console.log(JSON.stringify({ bands: design.bands, perLevel: design.perLevel, hardest: design.max }));
expect('hardest board is 15 pieces or fewer', design.max <= 15, String(design.max));
expect('MASTER is exactly 15 pieces', design.perLevel[4].high === 15, JSON.stringify(design.perLevel[4]));
expect('level piece ranges', JSON.stringify(design.perLevel.map(p => [p.low, p.high])) ===
  JSON.stringify(design.bands), JSON.stringify(design.perLevel));
expect('piece count follows the level target', design.problems.length === 0, design.problems.slice(0, 6).join(', '));
expect('no sliver pieces', design.minPiece >= 4, String(design.minPiece));
expect('pieces are within 2x of the board average', design.maxRatio <= 2, design.maxRatio.toFixed(2));

/* ---------- 2. species table ---------- */
const species = vm.runInContext(`
(() => {
  const cats = ['海','水辺','森','草原','山','南国','夜'];
  const out = { ids: [], problems: [], colours: new Set(), sizes: [], spans: [] };
  const seen = new Set();
  for (const v of BIRDS) {
    if (seen.has(v.id)) out.problems.push('dup ' + v.id);
    seen.add(v.id);
    if (!cats.includes(v.category)) out.problems.push('category ' + v.id);
    for (const f of ['ja','en','descJa','descEn','habitatJa','habitatEn','foodJa','foodEn','shape'])
      if (!v[f] || !String(v[f]).trim()) out.problems.push(f + ' ' + v.id);
    if (!(v.length > 0)) out.problems.push('length ' + v.id);
    if (!(v.span >= 0)) out.problems.push('span ' + v.id);
    if (v.descJa.length < 10 || v.descEn.length < 15) out.problems.push('desc ' + v.id);
    out.sizes.push(v.length); out.spans.push(v.span);
    for (const ch of v.shape) if (ch !== '.' && ch !== '/') out.colours.add(ch);
  }
  return { problems: out.problems, coloursUsed: [...out.colours].sort().join(''),
           minLength: Math.min(...out.sizes), maxLength: Math.max(...out.sizes) };
})()
`, context);
expect('species table complete', species.problems.length === 0, species.problems.slice(0, 6).join(', '));
const paletteLetters = vm.runInContext('Object.keys(COLORS).join("")', context);
expect('shape colours all defined', [...species.coloursUsed].every(c => paletteLetters.includes(c)),
  species.coloursUsed + ' vs ' + paletteLetters);
expect('bird sizes plausible', species.minLength <= 10 && species.maxLength >= 100, String(species.minLength));

/* ---------- 3. free / PRO boundary ---------- */
const rules = vm.runInContext(`
(() => {
  const out = [];
  for (const v of BIRDS) {
    const empty = {};
    const half = { [v.id + '-0']: true };
    const beginner = { [v.id + '-0']: true, [v.id + '-1']: true };
    out.push({
      id: v.id,
      free: [0,1,2,3,4].map(l => levelUnlocked(empty, v.id, l)),
      half: [0,1,2,3,4].map(l => levelUnlocked(half, v.id, l)),
      beginner: [0,1,2,3,4].map(l => levelUnlocked(beginner, v.id, l)),
      higher: [0,1,2,3,4].map(l => levelUnlocked(empty, v.id, l)),
      cardFree: cardUnlocked({ [v.id + '-2']: true }, v.id),
      cardHigher: cardUnlocked({ [v.id + '-4']: true }, v.id),
      cardPro: cardUnlocked(empty, v.id),
      tier: [0,1,2,3,4].map(tierOfLevel)
    });
  }
  return out;
})()
`, context);
expect('100 rule rows', rules.length === 100);
let ruleErrors = [];
for (const r of rules) {
  if (JSON.stringify(r.free) !== JSON.stringify([true, true, true, true, true])) ruleErrors.push('free ' + r.id);
  if (JSON.stringify(r.half) !== JSON.stringify(r.free)) ruleErrors.push('half ' + r.id);
  if (JSON.stringify(r.beginner) !== JSON.stringify(r.free)) ruleErrors.push('beginner ' + r.id);
  if (JSON.stringify(r.higher) !== JSON.stringify(r.free)) ruleErrors.push('higher ' + r.id);
  if (JSON.stringify(r.tier) !== JSON.stringify([0, 0, 1, 1, 2])) ruleErrors.push('tier ' + r.id);
  if (!r.cardFree) ruleErrors.push('card ' + r.id);
  if (!r.cardHigher) ruleErrors.push('card higher ' + r.id);
  if (r.cardPro) ruleErrors.push('card pro ' + r.id);
}
expect('every board is free', ruleErrors.length === 0, ruleErrors.slice(0, 5).join(', '));
expect('card needs a real clear (PRO does not hand out cards)',
  vm.runInContext("cardUnlocked({}, 'swan_mute') === false && cardUnlocked({ 'swan_mute-1': true }, 'swan_mute') === false && cardUnlocked({ 'swan_mute-2': true }, 'swan_mute') === true && cardUnlocked({ 'swan_mute-4': true }, 'swan_mute') === true", context));

/* ---------- 4. the app is free: no product, no price table ---------- */
const LANG_KEYS = vm.runInContext('LANGUAGE_KEYS', context);
expect('12 languages', LANG_KEYS.length === 12 && new Set(LANG_KEYS).size === 12, LANG_KEYS.join(','));
const appSource = fs.readFileSync(path.join(__dirname, 'app.js'), 'utf8');
expect('no in-app purchase in the app', !/StoreKit|PentoPro|buyPro|PRO_PRODUCT_ID|proPriceText/.test(appSource));
expect('no purchase screen ships', !fs.readFileSync(path.join(__dirname, 'index.html'), 'utf8').includes('pro.js'));

/* ---------- 5. every tr() key exists in all ten translated languages ---------- */
const locales = vm.runInContext('LOCALES', context);
const appSrc = fs.readFileSync(path.join(__dirname, 'app.js'), 'utf8');
const trKeys = new Set();
const re = /tr\('((?:[^'\\]|\\.)*)','((?:[^'\\]|\\.)*)'\)/g;
let m;
while ((m = re.exec(appSrc))) trKeys.add(m[2]);
let i18nErrors = [];
for (const lang of LANG_KEYS.slice(2)) {
  for (const key of trKeys) {
    const value = locales[lang] ? locales[lang][key] : null;
    if (!value || !value.trim()) i18nErrors.push(lang + ':' + key);
  }
}
expect('all tr() keys translated', i18nErrors.length === 0, i18nErrors.slice(0, 6).join(' | '));
const keySets = LANG_KEYS.slice(2).map((lang) => Object.keys(locales[lang]).sort().join('\n'));
expect('same key set in every language', new Set(keySets).size === 1);

/* ---------- 6. copy matches what the app actually does ---------- */
const FREE_COPY = [
  'すべての面を無料で遊べます。難易度はピースの数で決まります。',
  '完全無料・全515面が遊べます。',
  'HARD以上をクリアすると、その鳥のカードがコレクションに加わり、パークに登場します。',
];
for (const line of FREE_COPY) expect('free copy: ' + line, appSource.includes(line));
expect('no PRO copy left', !/PRO|買い切り/.test(appSource));
expect('book stays free', appSource.includes("mode==='collection'&&!collected(v)"));
expect('collection ignores purchases', appSource.includes('function collected(v){return [HARD_INDEX,3,4].some(l=>save.clears[v.id+\'-\'+l]===true);}'));
expect('park uses the same collection rule', appSource.includes('const owned=BIRDS.filter(collected);'));
expect('3D park ships three.js and park3d.js',
  fs.existsSync(path.join(__dirname, 'assets/vendor/three.min.js')) && fs.existsSync(path.join(__dirname, 'park3d.js')) &&
  fs.readFileSync(path.join(__dirname, 'index.html'), 'utf8').includes('park3d.js'));

/* ---------- 7. book pagination is 12-16 per page ---------- */
expect('book pages 12-16 per page', /list\.length\/16/.test(appSrc) && /slice\(listPage\*16/.test(appSrc));

/* ---------- 8. no real brand or protected character in the names ---------- */
const BRANDS = [
  'angry birds', 'twitter', 'tweety', 'donald duck', 'daffy', 'woodstock',
  'road runner', 'pokemon', 'pokémon', 'pikachu', 'sanrio', 'disney', 'pixar',
  'アングリーバード', 'トゥイティー', 'ドナルドダック', 'ポケモン', 'ピカチュウ',
  'ディズニー', 'ピクサー', 'サンリオ',
];
const brandHits = vm.runInContext(`
(() => {
  const hits = [];
  const text = BIRDS.map(v => [v.ja, v.en, v.descJa, v.descEn].join(' ')).join(' \\n').toLowerCase();
  const list = ${JSON.stringify(BRANDS)};
  for (const brand of list) if (text.includes(brand)) hits.push(brand);
  return hits;
})()
`, context);
expect('no brand names', brandHits.length === 0, brandHits.join(', '));
const display = vm.runInContext('BIRDS.map(v => v.en).join(" ")', context);
expect('display names are common nouns', !/\b[A-Z]{2,}\b/.test(display), display.slice(0, 80));

/* ---------- 9. images exist for every bird ---------- */
let missingArt = [];
for (const v of vm.runInContext('BIRDS', context)) {
  for (const dir of ['assets/birds', 'assets/cutouts']) {
    const f = path.join(__dirname, dir, v.id + '.webp');
    if (!fs.existsSync(f) || fs.statSync(f).size < 1500) missingArt.push(dir + '/' + v.id);
  }
}
expect('100 illustrations + 100 cut-outs', missingArt.length === 0, missingArt.slice(0, 5).join(', '));

/* ---------- 9b. every bird has a real photograph and a credit ---------- */
const credits = vm.runInContext('PHOTO_CREDITS', context);
const LICENSES = ['CC0', 'Public domain', 'CC BY 2.0', 'CC BY 2.5', 'CC BY 3.0', 'CC BY 4.0',
  'CC BY-SA 2.0', 'CC BY-SA 2.5', 'CC BY-SA 3.0', 'CC BY-SA 4.0'];
let photoProblems = [];
let photoBytes = 0;
for (const v of vm.runInContext('BIRDS', context)) {
  const f = path.join(__dirname, 'assets/photos', v.id + '.webp');
  if (!fs.existsSync(f)) { photoProblems.push('missing ' + v.id); continue; }
  const size = fs.statSync(f).size;
  photoBytes += size;
  if (size < 3000) photoProblems.push('tiny ' + v.id);
  const c = credits[v.id];
  if (!c) { photoProblems.push('no credit ' + v.id); continue; }
  if (!LICENSES.includes(c.license)) photoProblems.push('licence ' + v.id + ' ' + c.license);
  if (!c.author || !c.author.trim()) photoProblems.push('author ' + v.id);
  if (!/^https?:\/\//.test(c.source || '')) photoProblems.push('source ' + v.id);
  if (c.file !== 'assets/photos/' + v.id + '.webp') photoProblems.push('file ' + v.id);
  if (!c.en || !c.ja) photoProblems.push('names ' + v.id);
}
expect('100 real photographs with credits', photoProblems.length === 0, photoProblems.slice(0, 6).join(', '));
expect('photo credits cover exactly the 100 birds', Object.keys(credits).length === 100, String(Object.keys(credits).length));
expect('photos stay light (< 4 MB)', photoBytes < 4 * 1024 * 1024, (photoBytes / 1024 / 1024).toFixed(2) + ' MB');
const cc0Share = Object.values(credits).filter(c => c.license === 'CC0').length;
expect('most photographs are CC0', cc0Share >= 80, cc0Share + '/100');
expect('park background', fs.existsSync(path.join(__dirname, 'assets/park/bird-park.webp')));

/* ---------- 10. the service worker pre-caches exactly the shipped birds ---------- */
const swSrc = fs.readFileSync(path.join(__dirname, 'sw.js'), 'utf8');
const swBirds = [...swSrc.matchAll(/assets\/birds\/([a-z0-9_]+)\.webp/g)].map(m => m[1]);
const swCuts = [...swSrc.matchAll(/assets\/cutouts\/([a-z0-9_]+)\.webp/g)].map(m => m[1]);
const swPhotos = [...swSrc.matchAll(/assets\/photos\/([a-z0-9_]+)\.webp/g)].map(m => m[1]);
const allIds = vm.runInContext('BIRDS.map(v => v.id)', context);
expect('service worker lists every bird', allIds.every(id => swBirds.includes(id) && swCuts.includes(id) && swPhotos.includes(id)),
  allIds.filter(id => !swBirds.includes(id) || !swPhotos.includes(id)).slice(0, 5).join(', '));
expect('service worker lists no extra bird', swBirds.every(id => allIds.includes(id)) && swCuts.every(id => allIds.includes(id)) && swPhotos.every(id => allIds.includes(id)),
  swBirds.filter(id => !allIds.includes(id)).slice(0, 5).join(', '));
expect('service worker ships the credits file', swSrc.includes("'./photo-credits.js'"));

/* ---------- 11. price and PRO text in all languages ---------- */
for (const lang of LANG_KEYS.slice(2)) {
  expect('price text ' + lang, locales[lang]['Price'] && locales[lang]['PRO benefits']);
}

/* ---------- 12. national birds: guide data and both quizzes ---------- */
const nat = vm.runInContext(`
(() => {
  const problems = [], ids = new Set();
  const birdIds = new Set(BIRDS.map(v => v.id));
  for (const b of NATIONAL_BIRDS) {
    if (ids.has(b.id)) problems.push('dup ' + b.id);
    ids.add(b.id);
    if (!/^[A-Z]{2}$/.test(b.code)) problems.push('code ' + b.id);
    for (const f of ['ja', 'en']) {
      if (!b.country[f] || !b.bird[f]) problems.push('names ' + f + ' ' + b.id);
      if (!b.since[f] || !b.by[f]) problems.push('date ' + f + ' ' + b.id);
      if (!b.reason[f] || b.reason[f].length < 60) problems.push('reason ' + f + ' ' + b.id);
      for (const fact of b.facts || []) if (!fact[f] || fact[f].length < 8) problems.push('fact ' + f + ' ' + b.id);
    }
    if (typeof b.official !== 'boolean') problems.push('official ' + b.id);
    if (!b.sci || !b.sci.trim()) problems.push('sci ' + b.id);
    if (b.birdId && !birdIds.has(b.birdId)) problems.push('birdId ' + b.id + ' ' + b.birdId);
    if (!(b.facts || []).length) problems.push('facts ' + b.id);
  }
  const japan = NATIONAL_BIRDS.find(b => b.id === 'japan');
  const banks = { jp: NAT_JP_QUESTIONS, world: NAT_WORLD_QUESTIONS };
  for (const [name, bank] of Object.entries(banks)) {
    if (bank.length < 8) problems.push('bank size ' + name);
    for (const [i, q] of bank.entries()) {
      const where = name + '#' + (i + 1);
      if (!q.q || !q.q.ja || !q.q.en) problems.push('question ' + where);
      if (!Array.isArray(q.opts) || q.opts.length !== 4) problems.push('opts ' + where);
      if (!(q.a >= 0 && q.a < 4)) problems.push('answer ' + where);
      if (new Set((q.opts || []).map(o => o.ja)).size !== (q.opts || []).length) problems.push('dup opts ' + where);
      for (const o of q.opts || []) if (!o.ja || !o.en) problems.push('opt text ' + where);
      if (!q.exp || !q.exp.ja || !q.exp.en || q.exp.ja.length < 40 || q.exp.en.length < 60) problems.push('explain ' + where);
      if (q.art && !birdIds.has(q.art)) problems.push('art ' + where);
      if (!q.art && name === 'world' && !/国/.test(q.q.ja)) problems.push('world prompt ' + where);
    }
  }
  const official = NATIONAL_BIRDS.filter(b => b.official).length;
  const linked = NATIONAL_BIRDS.filter(b => b.birdId).length;
  return { count: NATIONAL_BIRDS.length, official, linked, problems, japan: japan && [japan.bird.ja, japan.bird.en, japan.official, japan.since.ja],
           jp: NAT_JP_QUESTIONS.length, world: NAT_WORLD_QUESTIONS.length };
})()
`, context);
console.log(JSON.stringify({ nationalBirds: nat.count, official: nat.official, linked: nat.linked, jp: nat.jp, world: nat.world }));
expect('national bird guide is complete', nat.problems.length === 0, nat.problems.slice(0, 8).join(', '));
expect('national guide has 20+ countries', nat.count >= 20, String(nat.count));
expect('national guide mixes official and traditional', nat.official >= 10 && nat.official < nat.count, String(nat.official));
expect('japan is the green pheasant, chosen in 1947', JSON.stringify(nat.japan) === JSON.stringify(['キジ', 'Green pheasant', true, '1947年3月22日']), JSON.stringify(nat.japan));

console.log(failures.length ? `FAILED ${failures.length}\n- ` + failures.join('\n- ') : 'UNIT TESTS PASS');
if (failures.length) process.exit(1);
