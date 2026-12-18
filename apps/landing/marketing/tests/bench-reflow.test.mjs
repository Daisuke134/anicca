import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';

for (const page of ['managerbench', 'managerbench-ja']) {
  test(page + ' lets the title wrap and puts narrow chart bars below scores', () => {
    const html = readFileSync(new URL('../pages/' + page + '.html', import.meta.url), 'utf8');
    const narrow = html.match(/@media\s*\(max-width:\s*240px\)\s*\{([\s\S]*?)\n\}/)?.[1] ?? '';
    assert.match(narrow, /\.mb header\s*\{[^}]*flex-wrap:wrap/);
    assert.match(narrow, /\.ex-row\s*\{[^}]*grid-template-columns:minmax\(0,1fr\) auto/);
    assert.match(narrow, /\.ex-row>div\s*\{[^}]*grid-column:1\/-1;grid-row:2/);
  });
}
