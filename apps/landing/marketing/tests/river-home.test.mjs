import { readFileSync } from 'node:fs';
import test from 'node:test';
import assert from 'node:assert/strict';

for (const locale of ['en','ja']) {
  test(locale + ' offers direct play and discloses the optional comparison', () => {
    const page = readFileSync(new URL('../pages/' + locale + '.html', import.meta.url), 'utf8');
    const part = page.split('id="let-go"')[1]?.split('</section>')[0] || '';
    assert.ok(part.includes('href="https://anicca-let-go.successfulaloes64.chatgpt.site/"'));
    assert.ok(part.includes('/home/let-go.jpg'));
    assert.match(part, /30 (seconds|秒)|30秒/);
    assert.match(part, /0–4/);
    if (locale === "ja") assert.ok(part.includes('href="/let-go/"'));
    assert.match(part, locale==='ja' ? /任意/ : /optional/i);
    assert.match(part, locale==='ja' ? /悪化/ : /worse/);
  });
}
