import test from 'node:test';
import {runInNewContext} from 'node:vm';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';

for (const locale of ['en', 'ja']) {
  test(locale + ' stream pilot links directly to both channels and the archive', () => {
    const html = readFileSync(new URL('../pages/' + locale + '.html', import.meta.url), 'utf8');
    const card = html.split('<article data-channel="stream" data-stage="pilot">')[1].split('</article>')[0];
    for (const url of ['https://www.twitch.tv/anicca_ai_live',
                       'https://www.twitch.tv/anicca_ai_live/videos',
                       'https://www.youtube.com/channel/UCFGkrtiSTni-AZ9DUY6Q5EA/streams']) {
      assert.ok(card.includes('<a href="' + url + '">'), url);
    }
    const replay = locale === 'ja' ? '配信の録画を見る' : 'Watch the replay';
    assert.ok(card.includes('<a href="https://www.youtube.com/watch?v=AxYXImQY-2o">' + replay + '</a>'), replay);
    assert.equal(card.split('/streams"').length - 1, 1);
    assert.doesNotMatch(card, /\/live"|live now|配信中/i);
    assert.equal((html.match(/<iframe/gi) || []).length, locale === 'ja' ? 1 : 0);
  });
}

test('only the Japanese stream card offers an isolated, disposable ten-minute reflection', () => {
  const html = readFileSync(new URL('../pages/ja.html', import.meta.url), 'utf8');
  const card = html.split('<article data-channel="stream" data-stage="pilot">')[1].split('</article>')[0];
  const frame = card.match(/<iframe title="配信を見たあとの振り返り" sandbox="allow-scripts" [^>]*srcdoc="([^"]+)"><\/iframe>/);
  assert.ok(frame, 'missing isolated reflection');
  const source = frame[1];
  assert.match(source, /default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'/);
  assert.doesNotMatch(source, /<a\b|<form|\bsrc=|postMessage|fetch\(|storage|cookie|gtag|location|dataLayer/i);
  for (const text of ['戻れた', 'まだ', 'つらくなった', '答えない', 'やめる']) assert.ok(source.includes(text));
  const elements = {intro:{}, start:{}, waiting:{hidden:true}, choices:{hidden:true}, stop:{hidden:true}};
  let now = 100, resume, tick;
  runInNewContext(source.match(/<script>([\s\S]*?)<\/script>/)[1], {
    document: {getElementById: id => elements[id], addEventListener: (type, listener) => {
      assert.equal(type, 'visibilitychange');
      resume = listener;
    }},
    Date: {now: () => now},
    setTimeout: (fn, delay) => { tick = {fn, delay}; return 1; },
    clearTimeout: () => { tick = undefined; }
  });
  const {start, waiting, choices, stop} = elements;
  resume();
  assert.equal(tick, undefined);
  start.onclick();
  assert.equal(tick.delay, 600000);
  assert.equal(waiting.hidden, false);
  now += 599999;
  tick.fn();
  assert.equal(choices.hidden, true);
  assert.equal(tick.delay, 1);
  stop.onclick();
  now += 2;
  resume();
  assert.equal(choices.hidden, true);
  assert.equal(elements.intro.hidden, false);
  start.onclick();
  now += 600001;
  resume();
  assert.equal(choices.hidden, false);
  assert.equal(stop.hidden, false);
  choices.onclick({target:{tagName:'BUTTON'}});
  assert.equal(choices.hidden, true);
  assert.equal(stop.hidden, true);
  assert.equal(tick, undefined);
});
