import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';

for (const locale of ['en', 'ja']) {
  test(locale + ' stream pilot links directly to both channels and the archive', () => {
    const html = readFileSync(new URL('../pages/' + locale + '.html', import.meta.url), 'utf8');
    const card = html.split('<article data-channel="stream" data-stage="pilot">')[1].split('</article>')[0];
    for (const url of ['https://www.twitch.tv/anicca_ai_live',
                       'https://www.twitch.tv/anicca_ai_live/videos',
                       'https://www.youtube.com/channel/UCFGkrtiSTni-AZ9DUY6Q5EA/live',
                       'https://www.youtube.com/channel/UCFGkrtiSTni-AZ9DUY6Q5EA/streams']) {
      assert.ok(card.includes('<a href="' + url + '">'), url);
    }
    assert.doesNotMatch(card, /live now|配信中|<iframe/i);
  });
}
