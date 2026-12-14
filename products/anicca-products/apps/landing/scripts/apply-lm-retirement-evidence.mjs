#!/usr/bin/env node
// apply-lm-retirement-evidence.mjs — serve only the reviewed Life Manager retirement
// evidence at /lm without moving the pinned marketing revision.
//
// Life Manager is retired as a public service (2026-12). The canonical startup context
// (anicca PR #9846) binds a noindex retirement evidence page as the public record, but
// the pinned marketing overlay still ships the old lm.html. A full marketing repin would
// also publish unrelated unreviewed homepage changes, so — like the products catalog
// overlay — this step fetches only the reviewed evidence page at an immutable revision,
// verifies its SHA-256, and replaces just out/lm.html and its manager-release.json entry.
// Both netlify.toml files serve /lm as a forced 200 rewrite to /lm.html.
import { createHash } from 'node:crypto';
import { readFile, rm, writeFile } from 'node:fs/promises';
import { resolve } from 'node:path';
import { pathToFileURL } from 'node:url';

const ROUTE = { publicRoute: '/lm', source: 'pages/life-manager-en.html', exportPath: 'lm.html' };
const sha256 = (bytes) => createHash('sha256').update(bytes).digest('hex');

export async function applyLmRetirementEvidence({
  revision = process.env.LM_RETIREMENT_REVISION,
  expectedHash = process.env.LM_RETIREMENT_SHA256,
  outputDir = 'out',
  fetchImpl = fetch,
} = {}) {
  if (!/^[a-f0-9]{40}$/.test(revision || '')) throw new Error('Immutable retirement evidence revision required');
  if (!/^[a-f0-9]{64}$/.test(expectedHash || '')) throw new Error('Reviewed retirement evidence hash required');

  const url = `https://raw.githubusercontent.com/Daisuke134/anicca/${revision}/apps/landing/marketing/${ROUTE.source}`;
  const response = await fetchImpl(url);
  if (!response.ok) throw new Error(`Retirement evidence HTTP ${response.status}: ${url}`);
  const bytes = Buffer.from(await response.arrayBuffer());
  if (sha256(bytes) !== expectedHash) throw new Error('Retirement evidence integrity mismatch');

  const html = bytes.toString('utf8');
  if (!html.includes('Life Manager has been retired as a public service.')) {
    throw new Error('Retirement evidence must state the retirement');
  }
  if (!/<meta name="life-manager-context-version" content="[^"]+">/.test(html)) {
    throw new Error('Retirement evidence must carry the startup context version');
  }
  if (!/<meta name="life-manager-context-digest" content="[0-9a-f]{64}">/.test(html)) {
    throw new Error('Retirement evidence must carry the startup context digest');
  }
  if (!html.includes('noindex')) throw new Error('Retirement evidence must stay noindex');
  if (/<a\b|<form\b|<script\b|railway\.app|buy\.stripe/i.test(html)) {
    throw new Error('Retirement evidence must not contain interactive or commercial content');
  }

  const receiptPath = resolve(outputDir, 'manager-release.json');
  const receipt = JSON.parse(await readFile(receiptPath, 'utf8'));
  if (!Array.isArray(receipt.files)) throw new Error('Marketing release receipt is invalid');
  const matches = receipt.files.filter((file) => file.public_route === ROUTE.publicRoute);
  if (matches.length !== 1) throw new Error(`Expected one canonical route: ${ROUTE.publicRoute}`);
  const entry = matches[0];
  if (entry.source !== ROUTE.source || entry.export_path !== ROUTE.exportPath) {
    throw new Error(`Unexpected retirement route mapping: ${ROUTE.publicRoute}`);
  }
  entry.sha256 = expectedHash;
  entry.source_revision = revision;
  receipt.lm_retirement_revision = revision;

  const path = resolve(outputDir, ROUTE.exportPath);
  await writeFile(path, bytes);
  await rm(path.replace(/\.html$/, '.txt'), { force: true });
  await writeFile(receiptPath, JSON.stringify(receipt, null, 2) + '\n');
  return receipt;
}

if (process.argv[1] && import.meta.url === pathToFileURL(resolve(process.argv[1])).href) {
  const receipt = await applyLmRetirementEvidence();
  console.log(`Verified Life Manager retirement evidence: ${receipt.lm_retirement_revision} -> ${ROUTE.exportPath}`);
}
