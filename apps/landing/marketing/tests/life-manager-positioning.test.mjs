import test from 'node:test';
import { contextDigest } from '../../../../scripts/startup-context/lib.mjs';
import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { readFileSync } from 'node:fs';

const root = new URL('../', import.meta.url);
const read = (path) => readFileSync(new URL(path, root), 'utf8');
const sha256 = (path) => createHash('sha256').update(readFileSync(new URL(path, root))).digest('hex');

test('English /lm preserves the retired product record without reopening signup', () => {
  const context = JSON.parse(read('../../../.agents/startup-context.json'));
  const { product } = context.links;
  assert.equal(product.status, 'retired');
  assert.equal(product.url, 'https://aniccaai.com/lm');

  const manifest = JSON.parse(read('route-manifest.json'));
  const entries = manifest.files.filter((file) => file.public_route === '/lm');
  assert.equal(entries.length, 1);
  const [entry] = entries;
  assert.equal(entry.source, 'pages/life-manager-en.html');
  assert.equal(entry.export_path, 'lm.html');
  assert.equal(entry.sha256, sha256(entry.source));

  const html = read(entry.source);
  assert.ok(html.includes(`<link rel="canonical" href="${product.url}">`));
  assert.ok(html.includes(`<meta name="life-manager-context-version" content="${context.context_version}">`));
  assert.ok(html.includes(`<meta name="life-manager-context-digest" content="${contextDigest(context)}">`));
  assert.match(html, /<meta name="robots" content="noindex(?:,[^"]*)?">/i);
  assert.match(html, /Life Manager has been retired as a public service\./);
  assert.match(html, /No new signups, trials, or paid subscriptions are offered\./);
  assert.doesNotMatch(html, /<(?:a|form|script|button|iframe)\b|data-lm-cloud-entry|railway\.app|buy\.stripe/i);
});

test('Stored Japanese Life Manager template preserves its existing product copy', () => {
  const html = read('pages/life-manager.html');

  assert.match(html, /仕事、お金、日々の用事、体と心をひとつで管理する自発型マネージャーとして開発中です/);
  assert.match(html, /同じオープンソースコア/);
  assert.match(html, /専用Maritime VM/);
  assert.match(html, /スマートフォン/);
  assert.match(html, /Googleログインは本人確認だけに使います/);
  assert.match(html, /確認済みの進捗・結果はログイン時のメールへ報告する設計です/);
  assert.match(html, /登録時にCalendarやGmail受信箱、タスク、目標、予算、振込先情報は求めません/);
  assert.match(html, /公開前にはPublisher Certificationと、Agentの各バージョンごとのSkill・設定内容の確認がCapafy上で必要です/);
  assert.match(html, /Capafyの確認前に公開や収益を報告しません/);
  assert.match(html, /収益は保証されません/);
  assert.doesNotMatch(html, /ホスト版はカレンダー管理から/);
  assert.doesNotMatch(html, /CLOUD · CALENDAR ASSISTANT/);
  assert.match(html, /href="https:\/\/life-call-production\.up\.railway\.app\/maritime\?source=landing&amp;lang=ja"/);
  assert.equal((html.match(/<a[^>]*data-lm-cloud-entry/g) || []).length, 3);
  assert.doesNotMatch(html, /href="\/maritime\?source=landing/);
  assert.doesNotMatch(html, /start_calendar=1/);
  assert.match(html, /Life Manager CloudはMaritime上にホストされ、ユーザーごとに専用エージェントが用意され、そのエージェントはMaritime上にある自分のコンピュータで働きます。/);
  assert.match(html, /Capafy/);
  assert.doesNotMatch(html, /実際の活動記録ではありません|class="dashboard"/);
  const manifest = JSON.parse(read('route-manifest.json'));
  assert.equal(manifest.files.find((file) => file.public_route === '/lm/ja').sha256, sha256('pages/life-manager.html'));
});

test('every published overlay file matches its immutable manifest hash', () => {
  const manifest = JSON.parse(read('route-manifest.json'));

  for (const file of manifest.files) {
    assert.equal(sha256(file.source), file.sha256, `stale SHA-256 for ${file.source}`);
  }
});

test('single gate: the marketing package publishes no /maritime route', () => {
  const manifest = JSON.parse(read('route-manifest.json'));
  assert.equal(manifest.files.find((file) => file.public_route === '/maritime'), undefined);
  assert.equal(manifest.files.find((file) => file.export_path === 'maritime.html'), undefined);
});
