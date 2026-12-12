import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync, readdirSync} from 'node:fs';
import {fileURLToPath} from 'node:url';
import {renderToStaticMarkup} from 'react-dom/server';
import {compiled} from './helpers/render-module.mjs';

process.chdir(fileURLToPath(new URL('../', import.meta.url)));
const {default: article, generateMetadata} = await import(compiled(new URL('../app/blog/[slug]/page.tsx', import.meta.url)));
const posts = readdirSync('data/research').filter(name => name.startsWith('elevenlabs-'));
for (const file of posts) {
  test(`one heading and merchant-free affiliate description for ${file}`, async () => {
    const params = {slug: file.slice(0, -5)};
    const html = renderToStaticMarkup(article({params}));
    assert.equal(html.match(/<h1\b/g)?.length ?? 0, 1);
    const {description} = await generateMetadata({params});
    const {project} = JSON.parse(readFileSync(`data/research/${file}`, 'utf8'));
    if (project === 'AFFILIATE DECISION GUIDE') {
      assert.doesNotMatch(description, /elevenlabs/i);
    }
  });
}

test('editorial notes do not appear in public copy or search snippets', async () => {
  for (const slug of ['viral-hooks-for-youtube-shorts', 'frases-para-iniciar-un-video-de-youtube', 'tiktok-hook-reibun-ja']) {
    const {markdown} = JSON.parse(readFileSync(`data/research/${slug}.json`));
    const {description} = await generateMetadata({params: {slug}});
    assert.ok(!/以下が英語SEO記事の完成稿|\[ADD:|どれもAIエージェント/.test(markdown + description), slug);
  }
});

test('the duplicate subtitle experiment permanently redirects in both deploy roots', () => {
  for (const path of ['netlify.toml', '../../netlify.toml']) {
    const rules = readFileSync(path, 'utf8').split('[[redirects]]').slice(1);
    const rule = rules.find(r => r.includes('"/blog/elevenlabs-subtitle-translator-for-creators-experiment-93c7dae9cd00"'));
    assert.ok(rule, path);
    assert.match(rule, /to = "\/blog\/elevenlabs-subtitle-translator-for-creators"/);
    assert.match(rule, /status = 301/);
    assert.match(rule, /force = true/);
  }
});
