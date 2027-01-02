// Build adapter: preserve the existing full export; replace only approved marketing routes.
import { createHash } from 'node:crypto';
import { mkdir, writeFile, rm } from 'node:fs/promises';
import { resolve, dirname } from 'node:path';
const revision = process.env.MANAGER_MARKETING_REVISION;
if (!/^[a-f0-9]{40}$/.test(revision || '')) throw new Error('Immutable canonical revision required');
const maxAttempts = Math.max(1, Number(process.env.MANAGER_MARKETING_FETCH_ATTEMPTS || 4));
const baseDelayMs = Math.max(0, Number(process.env.MANAGER_MARKETING_RETRY_DELAY_MS ?? 1000));
const isRetryableStatus = status => status === 429 || status >= 500;
async function fetchWithRetry(url, label) {
  for (let attempt = 1; attempt <= maxAttempts; attempt++) {
    try {
      const response = await fetch(url);
      if (response.ok) return response;
      if (!isRetryableStatus(response.status) || attempt === maxAttempts) {
        throw new Error(`${label} HTTP ${response.status}`);
      }
    } catch (error) {
      if (error instanceof Error && error.message.startsWith(`${label} HTTP `)) throw error;
      if (attempt === maxAttempts) throw error;
    }
    if (baseDelayMs > 0) {
      await new Promise(done => setTimeout(done, baseDelayMs * 2 ** (attempt - 1)));
    }
  }
}
const base = `https://raw.githubusercontent.com/Daisuke134/life-manager/${revision}/apps/landing/marketing/`;
const response = await fetchWithRetry(base + 'route-manifest.json', 'Manifest');
const manifest = await response.json();
const stageOnly = process.argv.includes('--stage');
const appFiles = ['published-apps.json', 'apps/6755129214.webp', 'apps/6759667221.webp', 'apps/6759514159.png', 'apps/6757726663.webp', 'apps/6762143790.webp', 'apps/6766485903.webp'];
const allowed = new Set([...appFiles.map(path => 'assets/manager-site/' + path), 'managerbench.html', 'managerbench/ja.html', 'about.html', 'about/ja.html', 'cv.pdf', 'index.html', 'en.html', 'ja.html', 'dais.html', 'dais/ja.html', 'lm.html', 'lm/ja.html', 'assets/manager-site/styles.css', 'assets/manager-site/writer-cta-url.js']);
if (manifest.files.length !== allowed.size) throw new Error('Unexpected file count');
const staged = [];
for (const file of manifest.files) {
  if (!allowed.delete(file.export_path) || file.source !== (file.export_path.startsWith('assets/manager-site/') ? file.export_path.replace('assets/manager-site/', 'assets/') : file.source) || !/^(pages\/[a-z-]+\.html|assets\/(?:public-resume\.pdf|styles\.css|writer-cta-url\.js|published-apps\.json|apps\/[0-9]+\.(?:webp|png)))$/.test(file.source)) throw new Error('Non-allowlisted path');
  const result = await fetchWithRetry(base + file.source, 'Source');
  const bytes = Buffer.from(await result.arrayBuffer());
  if (createHash('sha256').update(bytes).digest('hex') !== file.sha256) throw new Error('Integrity mismatch');
  if (!stageOnly || appFiles.includes(file.source.replace('assets/', ''))) staged.push([resolve(stageOnly ? 'public' : 'out', file.export_path), bytes]);
}
for (const [path, bytes] of staged) {
  await mkdir(dirname(path), { recursive: true }); await writeFile(path, bytes);
  // Retired RSC payloads must not let existing Next links render the old marketing page.
  // A missing static-export payload makes Next fall back to a normal page navigation.
  if (path.endsWith('.html')) await rm(path.replace(/\.html$/, '.txt'), { force: true });
}
if (!stageOnly) await writeFile('out/manager-release.json', JSON.stringify({ source: manifest.source_authority, revision, files: manifest.files }, null, 2) + '\n');
console.log(`Verified marketing package: ${revision}; ${staged.length} files, full export preserved`);
