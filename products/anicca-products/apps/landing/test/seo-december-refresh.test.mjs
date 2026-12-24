import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync, readdirSync} from 'node:fs';
import {fileURLToPath} from 'node:url';
import {compiled} from './helpers/render-module.mjs';

process.chdir(fileURLToPath(new URL('../', import.meta.url)));
const text = file => readFileSync(file, 'utf8');
const post = slug => JSON.parse(text('data/research/'+slug+'.json'));
test('search snippets preserve free download and comparison scope', async () => {
  const {generateMetadata} = await import(compiled(new URL('../app/best-affirmation-apps/page.tsx', import.meta.url)));
  const result = generateMetadata();
  assert.match(result.description, /What’s free, who each app fits/);
  assert.equal(result.description, result.openGraph.description);
  assert.match(text('app/affirmation-app/page.tsx'), /Affirmations for iPhone.*Free Download/);
});
test('self-esteem mentions the free self-check and keeps the newer title', async () => {
  const {getJaAffirmationProblem} = await import(compiled(new URL('../lib/ja-affirmation-problems.ts', import.meta.url)));
  const row = getJaAffirmationProblem('self-esteem');
  assert.match(row.title, /20選/);
  assert.match(row.metaDescription, /無料のタイプ別セルフチェック/);
  assert.match(row.intro, /セルフチェック/);
});
test('article excerpts retain attribution and affiliate disclosure', () => {
  const tiktok = post('tiktok-hook-reibun-ja');
  assert.doesNotMatch(tiktok.markdown, /すべてHook Labで作りました/);
  assert.match(tiktok.markdown, /ct=hooklab_blog/);
  assert.match(post('zero-human-companies-2026').description, /Nat Eliason/);
  const voice = post('elevenlabs-voice-isolator-for-creators');
  assert.match(voice.description, /1,000 credits per minute/);
  assert.doesNotMatch(voice.description, /ElevenLabs/i);
  assert.match(voice.markdown, /affiliate link/);
});
test('comparison guides have the reviewed title or introduction', () => {
  const guide = slug => text('public/guides/'+slug+'/index.html');
  assert.match(guide('compare/gratitude-journal-apps'), /<p>Looking for a gratitude journal app/);
  assert.match(guide('what-does-this-text-mean-app'), /<title>What Does This Text Mean\?/);
  assert.match(guide('compare/text-message-interpreter-apps'), /<title>Text Message Interpreter Apps Compared/);
});
test('experiment variants stay accessible but only their parent is indexed', async () => {
  const {generateMetadata} = await import(compiled(new URL('../app/blog/[slug]/page.tsx', import.meta.url)));
  const variants = readdirSync('data/research').filter(f => /^elevenlabs-.*-experiment-[0-9a-f]{12}\.json$/.test(f));
  assert.ok(variants.length >= 8);
  for (const filename of variants) {
    const slug = filename.slice(0, -5);
    const lookup = async name => (await generateMetadata({params:{slug:name}})).robots;
    assert.deepEqual(await lookup(slug), {index:false, follow:true});
    assert.deepEqual(await lookup(slug.split('-experiment-')[0]), {index:true, follow:true});
  }
});
