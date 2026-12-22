// Synthetic UI checks against the actual offline page. No network or saved downloads.
const { JSDOM } = require('jsdom');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const { execFileSync } = require('node:child_process');
const { mkdtempSync, rmSync, writeFileSync } = fs;
const { tmpdir } = require('node:os');
const { join } = require('node:path');
const html = fs.readFileSync('review-v2.html', 'utf8');
const panels = JSON.parse(fs.readFileSync('panels.json'));
assert.ok(html.includes(fs.readFileSync('new.js', 'utf8')));
assert.deepEqual(JSON.parse(html.split('const panels=')[1].split(';\n')[0]), panels);
for (const panel of panels) {
  const { window: w } = new JSDOM(html, { runScripts: 'outside-only' });
  const doc = w.document, outputs = [];
  w.Blob = class { constructor(parts) { this.value = JSON.parse(parts.join('')); } };
  w.URL.createObjectURL = blob => { outputs.push(blob.value); return 'blob:fixture'; };
  w.URL.revokeObjectURL = () => {};
  w.HTMLAnchorElement.prototype.click = () => {};
  w.eval(doc.querySelector('script').textContent);
  const click = text => [...doc.querySelectorAll('button')].find(b => b.textContent.includes(text)).click();
  const consent = doc.querySelector('#consent');
  doc.querySelector('#panel').value = String(panel.panel);
  consent.click();
  click('開始');
  assert.ok(doc.querySelector('#panel').disabled);
  doc.querySelector('[name=primary][value=B]').click();
  click('次へ');
  click('結果をJSON');
  assert.equal(outputs[0].stage, 'partial');
  assert.equal(outputs[0].source_type, 'synthetic');
  assert.equal(outputs[0].ratings[0].secondary, 'missing');
  for (let i = 1; i < 22; i++) click('次へ');
  click('結果をJSON');
  assert.equal(outputs[1].stage, 'final');
  assert.deepEqual(outputs[1].ratings.map(r => r.qid), panel.items.map(q => q.qid));
  if (panel.panel % 2) consent.click(); else click('同意を撤回');
  click('撤回票');
  assert.equal(outputs[2].stage, 'withdrawn');
  assert.equal(outputs[2].consent, false);
  assert.deepEqual(outputs[2].ratings, []);
  assert.equal(new Set(outputs.map(row => row.rater_id)).size, 1);
  consent.click();
  click('開始');
  click('結果をJSON');
  assert.equal(outputs.length, 3);
  const dir = mkdtempSync(join(tmpdir(), 'review-test-'));
  try {
    const audit = () => JSON.parse(execFileSync('python3', ['-B', 'audit_reviews.py', dir], { encoding: 'utf8' }));
    const stage = row => writeFileSync(join(dir, row.stage + '.json'), JSON.stringify(row));
    stage(outputs[0]);
    stage(outputs[1]);
    const before = audit();
    assert.equal(before.synthetic_finals, 1);
    assert.equal(before.human_status, 'NOT_MEASURED');
    stage(outputs[2]);
    const after = audit();
    assert.equal(after.withdrawn, 1);
    assert.equal(after.synthetic_finals, 0);
    assert.deepEqual(after.counts, {});
  } finally {
    rmSync(dir, { recursive: true });
    w.close();
  }
}
console.log('PASS 4 panels, 88 slots, partial/final/withdrawal, synthetic only');
