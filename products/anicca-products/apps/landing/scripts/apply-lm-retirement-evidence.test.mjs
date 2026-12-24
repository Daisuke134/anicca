import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { mkdtemp, readFile, rm, writeFile } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import test from 'node:test';
import { applyLmRetirementEvidence } from './apply-lm-retirement-evidence.mjs';

const REVISION = '11c90bc037a237b3e7cc4ce5bac1e4caf98bd20e';
const DIGEST = 'cbcf7c4e74781a0f459aa6811e755b0e56959a34e3a610b6b277d15384a0564a';
const validPage = `<!doctype html><html><head><meta name="robots" content="noindex,follow"><meta name="life-manager-context-version" content="2026-10-20.1"><meta name="life-manager-context-digest" content="${DIGEST}"></head><body><p>Life Manager has been retired as a public service.</p></body></html>`;
const validHash = createHash('sha256').update(validPage).digest('hex');

const fetchOk = (body) => async () => ({ ok: true, arrayBuffer: async () => Buffer.from(body) });
const fetch404 = async () => ({ ok: false, status: 404 });

async function fixture() {
  const dir = await mkdtemp(join(tmpdir(), 'lm-evidence-'));
  const receipt = {
    source: 'test',
    revision: 'd4fd1018d4efaf6840866d6951b7e27885fe90b6',
    files: [
      { public_route: '/', source: 'pages/index-en.html', export_path: 'index.html', sha256: 'a'.repeat(64) },
      { public_route: '/lm', source: 'pages/life-manager-en.html', export_path: 'lm.html', sha256: 'b'.repeat(64) },
      { public_route: '/lm/ja', source: 'pages/life-manager-ja.html', export_path: 'lm/ja.html', sha256: 'c'.repeat(64) },
    ],
  };
  await writeFile(join(dir, 'manager-release.json'), JSON.stringify(receipt));
  return { dir, receipt };
}

test('applies the reviewed evidence page to only the /lm route', async () => {
  const { dir } = await fixture();
  try {
    const receipt = await applyLmRetirementEvidence({
      revision: REVISION,
      expectedHash: validHash,
      outputDir: dir,
      fetchImpl: fetchOk(validPage),
    });
    assert.equal(await readFile(join(dir, 'lm.html'), 'utf8'), validPage);
    assert.equal(receipt.lm_retirement_revision, REVISION);
    const files = receipt.files;
    assert.deepEqual(
      files.find((f) => f.public_route === '/lm'),
      { public_route: '/lm', source: 'pages/life-manager-en.html', export_path: 'lm.html', sha256: validHash, source_revision: REVISION },
    );
    assert.equal(files.find((f) => f.public_route === '/').sha256, 'a'.repeat(64));
    assert.equal(files.find((f) => f.public_route === '/lm/ja').sha256, 'c'.repeat(64));
    assert.equal(receipt.revision, 'd4fd1018d4efaf6840866d6951b7e27885fe90b6');
  } finally {
    await rm(dir, { recursive: true, force: true });
  }
});

test('rejects an integrity mismatch', async () => {
  const { dir } = await fixture();
  try {
    await assert.rejects(
      applyLmRetirementEvidence({ revision: REVISION, expectedHash: 'f'.repeat(64), outputDir: dir, fetchImpl: fetchOk(validPage) }),
      /integrity mismatch/,
    );
  } finally {
    await rm(dir, { recursive: true, force: true });
  }
});

test('rejects interactive or commercial content', async () => {
  const { dir } = await fixture();
  const withLink = validPage.replace('</body>', '<a href="https://buy.stripe.com/x">buy</a></body>');
  try {
    await assert.rejects(
      applyLmRetirementEvidence({
        revision: REVISION,
        expectedHash: createHash('sha256').update(withLink).digest('hex'),
        outputDir: dir,
        fetchImpl: fetchOk(withLink),
      }),
      /interactive or commercial/,
    );
  } finally {
    await rm(dir, { recursive: true, force: true });
  }
});

test('rejects a page without the retirement statement', async () => {
  const { dir } = await fixture();
  const stale = validPage.replace('Life Manager has been retired as a public service.', 'Start Life Manager Cloud');
  try {
    await assert.rejects(
      applyLmRetirementEvidence({
        revision: REVISION,
        expectedHash: createHash('sha256').update(stale).digest('hex'),
        outputDir: dir,
        fetchImpl: fetchOk(stale),
      }),
      /must state the retirement/,
    );
  } finally {
    await rm(dir, { recursive: true, force: true });
  }
});

test('requires pinned revision, hash, and a reachable source', async () => {
  const { dir } = await fixture();
  try {
    await assert.rejects(applyLmRetirementEvidence({ revision: 'main', expectedHash: validHash, outputDir: dir }), /revision required/);
    await assert.rejects(applyLmRetirementEvidence({ revision: REVISION, outputDir: dir }), /hash required/);
    await assert.rejects(
      applyLmRetirementEvidence({ revision: REVISION, expectedHash: validHash, outputDir: dir, fetchImpl: fetch404 }),
      /HTTP 404/,
    );
  } finally {
    await rm(dir, { recursive: true, force: true });
  }
});
