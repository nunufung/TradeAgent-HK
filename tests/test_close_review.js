const { test } = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const root = path.join(__dirname, '../dashboard/space');
const card = {ticker:'0700', cutoff:'2026-12-08T10:06', action:'WAIT'};
const report = {source:'ZhuLinsen/daily_stock_analysis', research_only:true,
  ticker:'00700', tradeagent_action:'WAIT', card_cutoff_hkt:'2026-12-08T10:06:00+08:00',
  dsa_report_created_hkt:'2026-12-08T09:55:00+08:00', dsa_action:'buy',
  dsa_levels:{ideal_buy:'346', stop_loss:'340', take_profit:'355', secondary_buy:'<svg>'}};
function api() { return require(path.join(root,'assets/close-review.js')); }
test('Daily Ideas exposes a browser-only form, without network fallback or named submission fields', () => {
  const html = fs.readFileSync(path.join(root, 'index.html'), 'utf8');
  assert.match(html, /id="ideas-view"[\s\S]*id="close-review-form"/);
  assert.match(html, /src="\.\/assets\/close-review\.js"/);
  const form = html.match(/<form id="close-review-form"[\s\S]*?<\/form>/)[0];
  assert.doesNotMatch(form, /\sname=|\saction=/);
  const js = fs.readFileSync(path.join(root,'assets/close-review.js'),'utf8');
  assert.doesNotMatch(js, /\b(?:fetch|XMLHttpRequest|sendBeacon|localStorage|sessionStorage|innerHTML)\b/);
});
test('reads an eligible saved DSA comparison without treating its levels as fills', () => {
  const {readDsa} = api();
  const parsed = readDsa(JSON.stringify(report), card);
  assert.equal(parsed.action,'buy');
  assert.equal(parsed.levels.ideal_buy,'346');
  assert.equal(parsed.levels.secondary_buy,null);
  assert.equal(Object.hasOwn(parsed,'fill'),false);
});
test('rejects malformed, mismatched, post-cutoff and stale comparisons; no DSA is optional', () => {
  const {readDsa} = api();
  assert.equal(readDsa('', card),null);
  assert.throws(() => readDsa('{',card), /JSON/);
  for (const patch of [
    {ticker:'09988'}, {tradeagent_action:'BUY'}, {card_cutoff_hkt:'2026-12-08T10:05:00+08:00'},
    {dsa_report_created_hkt:'2026-12-08T10:08:00+08:00'},
    {dsa_report_created_hkt:'2026-12-06T09:55:00+08:00'},
    {dsa_report_created_hkt:'2026-12-08T09:55:00'},
    {dsa_report_created_hkt:'2026-11-31T09:55:00+08:00'},
    {research_only:false},
  ]) assert.throws(() => readDsa(JSON.stringify({...report,...patch}),card));
});
test('direction, trigger and fills are independent; unknown and untriggered are not losses', () => {
  const {reviewOutcome} = api();
  const result = reviewOutcome({reference:'347.60', close:'349.40', direction:'up', trigger:'unknown', fill:'unknown'});
  assert.equal(result.direction, 'hit'); assert.equal(result.trigger,'unknown'); assert.equal(result.fill,'unknown');
  const flat = reviewOutcome({reference:'347.6',close:'347.6', direction:'up',trigger:'not-triggered'});
  assert.equal(flat.direction,'flat'); assert.equal(flat.fill,'not-applicable');
  assert.equal(reviewOutcome({reference:'347.6', direction:'down'}).direction,'unscored');
  assert.throws(() => reviewOutcome({trigger:'unknown',fill:'filled'}),/觸發/);
});
