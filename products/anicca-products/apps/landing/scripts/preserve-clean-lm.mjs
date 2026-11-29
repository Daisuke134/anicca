#!/usr/bin/env node
// preserve-clean-lm.mjs — keep the Next-built /lm gate after the pinned marketing overlay.
//
// The canonical Life Manager marketing overlay is pinned to life-manager@02325f7, and that
// revision still ships lm.html / lm/ja.html with "Start Life Manager Cloud" CTAs to the
// retired Life Manager Railway app (life-call-production.up.railway.app). The deploy workflow
// applies the overlay to out/ *after* `next build`, so it replaced the clean Next /lm gate
// (#968) on every deploy: the post-deploy money-path smoke failed 7 times in a row
// (2026-11-28/29) and the automatic rollback restored the same stale page.
//
// This build-time step copies the Next-built gate pages to out/gate/, which is not in the
// overlay's allowlist, and fails the build if the Next page itself still links the retired
// app — so the deploy never publishes /lm with a dead CTA. Both netlify.toml files then
// serve /lm and /lm/ja from those copies (see the "gate" redirect blocks).

import { copyFile, mkdir, readFile } from 'node:fs/promises';

const RETIRED_RAILWAY = /life-call-production\.up\.railway\.app/i;
const pages = [
  { from: 'out/lm.html', to: 'out/gate/lm.html' },
  { from: 'out/lm/ja.html', to: 'out/gate/lm-ja.html' },
];

await mkdir('out/gate', { recursive: true });
for (const { from, to } of pages) {
  const html = await readFile(from, 'utf8');
  if (RETIRED_RAILWAY.test(html)) {
    throw new Error(`${from} links the retired Life Manager Railway app; /lm must hand off to the current manager CTA`);
  }
  await copyFile(from, to);
  console.log(`preserved clean gate page: ${from} -> ${to}`);
}
