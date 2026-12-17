import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';

const css = readFileSync(new URL('../content/bench/board.css', import.meta.url), 'utf8');

test('at 160 CSS pixels the comparison bar gets its own full-width track', () => {
  const narrow = css.match(/@media\s*\(max-width:\s*240px\)\s*\{([^]*?)\n\}/)?.[1] ?? '';
  assert.match(narrow, /\.ex-row\s*\{[^}]*grid-template-columns:\s*minmax\(0,\s*1fr\) auto/);
  assert.match(narrow, /\.ex-row>div\s*\{[^}]*grid-column:\s*1\s*\/\s*-1;\s*grid-row:\s*2/);
  for (const page of ['en', 'ja', 'managerbench', 'managerbench-ja']) {
    const html = readFileSync(new URL('../pages/' + page + '.html', import.meta.url), 'utf8');
    assert.ok(html.includes(narrow.trim()), 'Regenerate ' + page + ' with render-bench.py');
  }
});
