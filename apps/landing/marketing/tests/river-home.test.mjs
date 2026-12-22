import { readFileSync } from 'node:fs';
import test from 'node:test';
import assert from 'node:assert/strict';

for (const locale of ['en','ja']) {
  test(locale + ' offers direct play without recruiting or showing a questionnaire', () => {
    const page = readFileSync(new URL('../pages/' + locale + '.html', import.meta.url), 'utf8');
    const part = page.split('id="let-go"')[1]?.split('</section>')[0] || '';
    assert.ok(part.includes('href="https://anicca-let-go.successfulaloes64.chatgpt.site/"'));
    assert.ok(part.includes('/home/let-go.jpg'));
    assert.doesNotMatch(part, /optional comparison|任意で比較|0[–-]4|30 seconds|30秒|href="\/let-go\/"/i);
    assert.match(part, locale === 'ja' ? /日常での効果はまだ分かりません/ : /Lasting benefits are still unknown/);
  });
}
