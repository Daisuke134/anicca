#!/usr/bin/env node
/**
 * Verifies Daily Dhamma widget Swift data, App Store metadata, and (when strict
 * or after real verses land) data/verses.ts against banned misattributed quotes
 * and false count claims. Zero external dependencies.
 */
import fs from "fs";
import path from "path";
import { fileURLToPath } from "url";

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const ROOT = path.resolve(__dirname, "..");

const argv = process.argv.slice(2);
const hasFlag = (f) => argv.includes(f);
const getArg = (f, fallback) => {
  const i = argv.indexOf(f);
  return i >= 0 && i + 1 < argv.length ? argv[i + 1] : fallback;
};

const strictVerses =
  hasFlag("--strict-verses") ||
  fs.existsSync(path.join(ROOT, "__tests__", "verses.source.test.ts"));

const BANNED_PHRASES = [
  "peace comes from within",
  "the mind is everything",
  "what you think, you become",
  "do not dwell in the past",
  "share your light freely",
  "let go of the past, let go of the future",
  "wander alone like a rhinoceros horn",
  "khaggavisana sutta",
  "three things cannot be long hidden",
  "holding on to anger is like grasping a hot coal",
  "400+ verses",
];

function findBanned(text) {
  const lower = text.toLowerCase();
  return BANNED_PHRASES.filter((phrase) => lower.includes(phrase));
}

function fail(msg) {
  console.error(`FAIL: ${msg}`);
  process.exitCode = 1;
}

function checkWidget(swiftPath) {
  const src = fs.readFileSync(swiftPath, "utf8");
  const hits = findBanned(src);
  if (hits.length > 0) {
    fail(`${path.basename(swiftPath)} contains banned phrase(s): ${hits.join(", ")}`);
  }

  const blockMatch = src.match(/let\s+defaultVerses\s*=\s*\[([\s\S]*?)\]/);
  if (!blockMatch) {
    fail("Could not locate defaultVerses array in widget/index.swift");
    return [];
  }

  const tupleRe = /\("((?:[^"\\]|\\.)*)"\s*,\s*"((?:[^"\\]|\\.)*)"\)/g;
  const entries = [];
  let m;
  while ((m = tupleRe.exec(blockMatch[1])) !== null) {
    entries.push({ text: m[1], source: m[2] });
  }
  if (entries.length !== 8) {
    fail(`Expected 8 defaultVerses in widget/index.swift, found ${entries.length}`);
  }
  for (const [idx, e] of entries.entries()) {
    if (!/^Dhammapada, Verse \d+$/.test(e.source)) {
      fail(`widget defaultVerses[${idx}] source invalid: ${e.source}`);
    }
  }
  if (!src.includes('verseSource: "Dhammapada, Verse 5"')) {
    fail("widget placeholder/preview must cite Dhammapada, Verse 5");
  }
  return entries;
}

function checkMetadata(metaPath) {
  const src = fs.readFileSync(metaPath, "utf8");
  const hits = findBanned(src);
  if (hits.length > 0) {
    fail(`${path.basename(metaPath)} contains banned phrase(s): ${hits.join(", ")}`);
  }
}

function checkVerses(versesPath, widgetEntries) {
  const src = fs.readFileSync(versesPath, "utf8");
  const objRe = /\{\s*id:\s*(\d+),[\s\S]*?text:\s*"((?:[^"\\]|\\.)*)",[\s\S]*?textJa:\s*"((?:[^"\\]|\\.)*)",[\s\S]*?source:\s*"([^"]+)",[\s\S]*?chapter:\s*"([^"]+)",[\s\S]*?verseNumber:\s*"([^"]+)",[\s\S]*?isPremium:\s*(true|false)/g;
  const verses = [];
  let m;
  while ((m = objRe.exec(src)) !== null) {
    verses.push({
      id: Number(m[1]),
      text: m[2],
      textJa: m[3],
      source: m[4],
      chapter: m[5],
      verseNumber: m[6],
      isPremium: m[7] === "true",
    });
  }
  if (verses.length !== 50) fail(`Expected 50 verses in data/verses.ts, found ${verses.length}`);
  const free = verses.filter((v) => !v.isPremium);
  if (free.length !== 10) fail(`Expected 10 free verses, found ${free.length}`);
  const nums = new Set(verses.map((v) => v.verseNumber));
  if (nums.size !== verses.length) fail(`Duplicate verseNumber in data/verses.ts (${nums.size}/${verses.length})`);
  for (const v of verses) {
    if (v.source !== "Dhammapada") fail(`Verse id=${v.id} has non-Dhammapada source: ${v.source}`);
    if (!v.textJa.trim()) fail(`Verse id=${v.id} has empty textJa`);
    const vHits = findBanned(`${v.text} ${v.textJa}`);
    if (vHits.length > 0) fail(`Verse id=${v.id} contains banned phrase(s): ${vHits.join(", ")}`);
  }
  for (let i = 0; i < Math.min(8, widgetEntries.length, free.length); i++) {
    if (widgetEntries[i].text !== free[i].text) {
      fail(`widget defaultVerses[${i}] text differs from free verse id=${free[i].id}`);
    }
    const expectedSrc = `Dhammapada, ${free[i].verseNumber}`;
    if (widgetEntries[i].source !== expectedSrc) {
      fail(`widget defaultVerses[${i}] source "${widgetEntries[i].source}" != "${expectedSrc}"`);
    }
  }
  return verses.length;
}

const widgetPath = path.resolve(getArg("--widget", path.join(ROOT, "targets_backup", "widget", "index.swift")));
const metaPath = path.resolve(getArg("--metadata", path.join(ROOT, "app-store-metadata.md")));
const versesPath = path.resolve(getArg("--verses", path.join(ROOT, "data", "verses.ts")));

const widgetEntries = checkWidget(widgetPath);
checkMetadata(metaPath);
let versesChecked = 0;
if (strictVerses) {
  versesChecked = checkVerses(versesPath, widgetEntries);
}

if (!process.exitCode) {
  console.log(`PASS widget=${widgetEntries.length} metadata=ok strictVerses=${strictVerses} verses=${versesChecked}`);
}
