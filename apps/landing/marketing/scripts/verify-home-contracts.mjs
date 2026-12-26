// The dashboard and app home have mutually exclusive hero CTAs. Keep the
// dashboard tests intact. All shared and new cases also run on the candidate.
import {execFileSync} from 'node:child_process';
import {mkdtempSync, readdirSync, readFileSync, rmSync} from 'node:fs';
import {tmpdir} from 'node:os';
import {join, resolve} from 'node:path';
import {fileURLToPath} from 'node:url';
import assert from 'node:assert/strict';

const root = fileURLToPath(new URL('../../../../', import.meta.url));
const marketing = 'apps/landing/marketing';
const dashboard = '6f0d5b30abcf00ffcfb98f61b65dc2d8bc3dab7a';
const dirs = ['tests', 'scripts'];
const files = cwd => dirs.flatMap(dir => readdirSync(join(cwd, marketing, dir))
  .filter(name => name.endsWith('.test.mjs')).map(name => join(marketing, dir, name)));

// These exact cases describe the archived page. Match no files by glob or
// prefix. Cases from a mixed file, e.g. chart bookmarks, stay on both pages.
const dashboardCases = [
  'accept current pages and reject a stale locale or missing comparison',
  'locale video parity and Muse rebus motion contract on /en and /ja',
  'awesome-design-md monochrome palette (zero legacy green washes or neon borders)',
  'home overlay publishes exactly the three approved Values and preserves the mission',
  'only the Japanese stream card offers an isolated, disposable ten-minute reflection',
];
for (const lang of ['en','ja']) {
  for (const description of [
    ' ranks comparable intervention decisions ahead of historical visits',
    ' connected home, visible before the product gallery',
    ': D1 image-first ratio >= 4:1 and gallery precedes optional video stage',
    ': D2/D4/D5/D7 muse.ai parity, real App Store reviews, BehaviorBench, zero jargon, J-StarX',
    ': D3 hero leads with mission and preserves the app and intervention dashboard',
    ' visitors see all screens without switching tabs or filling a survey',
    ' card and articles can be opened directly and historical coverage is explicit',
    ' image-first product walkthrough and single store campaign',
    ' evidence is separate from feedback and health outcomes',
    ': app-first, real Apple link and scope',
    ' keeps the matched GPU run separate from the CPU comparison',
    ': app-first home keeps navigation, brand and reduced motion',
    ' leads with mission and keeps product, culture and primary recognition',
    ' follows model, evidence and interventions from the home page',
    ' offers direct play and discloses the optional comparison',
    ' channels show different statuses and separate reach from outcomes',
    ' stream pilot links directly to both channels and the archive',
  ]) dashboardCases.push(lang + description);
  // The archived layout had four campaign-aware links. The active contract
  // checks the five live locations, including the second language switch.
  for (const query of ['', '?ct=%20', '?ct=ig_ja&src=private', '?ct=a%26b', '?ct='+'a'.repeat(31)]) {
    dashboardCases.push(lang+' store and locale tracking '+query);
  }
}

// Node versions disagree on whether a file with no matching tests counts as
// a pass. Check the individual case titles, never a minimum passing total.
function verify(cwd, paths, options = []) {
  let output;
  try {
    output = execFileSync(process.execPath, ['--test','--test-reporter=tap',...options,...paths],
      {cwd,encoding:'utf8',maxBuffer:16*1024*1024});
  } catch (failure) {
    process.stderr.write(failure.stdout ?? '');
    throw failure;
  }
  return [...output.matchAll(/^ok \d+ - (.*)$/gm)].map(match => match[1])
    .filter(name => !paths.includes(name) && !/ # (SKIP|TODO)\b/i.test(name));
}

const supplied = process.argv[2];
const fixture = supplied ? resolve(supplied) : mkdtempSync(join(tmpdir(), 'dashboard-release-'));
try {
  if (supplied) {
    assert.equal(execFileSync('git',['rev-parse','HEAD'],{cwd:fixture,encoding:'utf8'}).trim(), dashboard);
    assert.equal(execFileSync('git',['status','--porcelain'],{cwd:fixture,encoding:'utf8'}), '');
  } else {
    const archive = execFileSync('git', ['archive',dashboard,marketing,'scripts/startup-context',
      '.agents/startup-context.json'], {cwd:root, maxBuffer:16*1024*1024});
    execFileSync('tar',['-xf','-','-C',fixture],{input:archive});
  }
  const previous = files(fixture);
  const live = files(root);
  const archived = [];
  let shared = 0;
  for (const file of previous) {
    assert.ok(live.includes(file), 'Missing test file: '+file);
    const titles = verify(fixture, [file]);
    archived.push(...titles);
    const expected = titles.filter(title => !dashboardCases.includes(title));
    const legacy = titles.filter(title => dashboardCases.includes(title));
    // A changed file runs in full even when an old title has been reused.
    // Only exact copies of the old suite may use the old design split.
    const same = readFileSync(join(root,file)).equals(readFileSync(join(fixture,file)));
    const options = [];
    if (same && legacy.length) {
      const exact = [...new Set(legacy.flatMap(name => [name,name.trimEnd()]))]
        .map(name => name.replace(/[.*+?^${}()|[\]\\]/g,'\\$&')).join('|');
      options.push('--test-name-pattern=^(?!<root>$)(?!(?:'+exact+')$).+');
    }
    const ran = verify(root, [file], options);
    assert.equal(ran.length, new Set(ran).size, 'Duplicate test title in '+file);
    for (const title of expected) assert.ok(ran.includes(title), file+' did not check '+title);
    shared += expected.length;
  }
  for (const title of dashboardCases) {
    assert.equal(archived.filter(name => name===title).length,1,'Missing or ambiguous archived case: '+title);
  }
  console.log('Dashboard passed '+archived.length+' at '+dashboard+' including '+dashboardCases.length+' dashboard-only cases');
  console.log('App home passed all '+shared+' shared cases');
  const current = live.filter(file => !previous.includes(file));
  assert.ok(current.length > 0);
  const added = verify(root, current);
  assert.ok(added.length > 0);
  console.log('App home passed '+added.length+' current cases');
} finally {
  if (!supplied) rmSync(fixture, {recursive:true, force:true});
}
