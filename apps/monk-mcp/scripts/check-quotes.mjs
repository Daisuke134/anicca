// Checks quotes before they go on an app, shirt, video or post.
// Input: JSON array of {"text": "...", "ref": "dhp277"} (ref is optional).
// Usage: node scripts/check-quotes.mjs quotes.json   (exit 1 if any quote is not verified)
//
// verified  = found word for word in the passage it cites
// wrong_ref = found word for word, but in another passage
// not_found = not in our source texts: do not present it as the Buddha's words
// Source texts: data/teachings.json (Dhammapada) and data/passages.json (other suttas).
import { readFileSync } from 'node:fs';
import { pathToFileURL } from 'node:url';

const load = (name) => JSON.parse(readFileSync(new URL(`../data/${name}`, import.meta.url), 'utf8'));
const norm = (s) => s.toLowerCase().replace(/[‘’]/g, "'").replace(/[“”]/g, '"').replace(/\s+/g, ' ').trim();
const passages = [...load('teachings.json').teachings, ...load('passages.json')];
const MIN_WORDS = 4; // shorter strings match by chance

export function checkQuote({ text, ref }) {
  const quote = norm(text ?? '').replace(/^["']+|["'.]+$/g, '');
  if (quote.split(' ').length < MIN_WORDS) return { text, status: 'too_short' };
  const hits = passages.filter((p) => norm(p.text).includes(quote)).map((p) => p.id);
  if (!hits.length) return { text, status: 'not_found' };
  if (ref && !hits.includes(ref)) return { text, status: 'wrong_ref', found_in: hits };
  return { text, status: 'verified', found_in: hits };
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  const results = JSON.parse(readFileSync(process.argv[2], 'utf8')).map(checkQuote);
  const summary = {};
  for (const r of results) summary[r.status] = (summary[r.status] ?? 0) + 1;
  console.log(JSON.stringify({ summary, results }, null, 1));
  process.exitCode = results.every((r) => r.status === 'verified') ? 0 : 1;
}
