import { getAllVerses } from '../data/verses';
import { savedVerses } from '../utils/bookmarks';

const verses = getAllVerses();
const free = verses.find(v => !v.isPremium)!;
const paid = verses.find(v => v.isPremium)!;

test('read saved verses newest first without changing the stored IDs', () => {
  const ids = Object.freeze([free.id, -1, paid.id]);
  expect(savedVerses(ids, true)).toEqual([paid, free]);
});

test('no saved text without premium, even when old bookmarks remain', () => {
  expect(savedVerses([paid.id, free.id], false)).toEqual([]);
});

test('empty and obsolete bookmarks do not produce blank cards', () => {
  expect(savedVerses([], true)).toEqual([]);
  expect(savedVerses([-1], true)).toEqual([]);
});

test('1.2.2 bookmarks keep the same identifiable verse without rewriting stored IDs', () => {
  // f891ba783 included ambiguous references and incorrectly labelled quotes.
  // Retired IDs must not point to one of the replacement verses.
  const old = Object.freeze(Array.from({ length: 50 }, (_, i) => i + 1));
  expect(savedVerses(old, true).map(v => [v.id, v.verseNumber])).toEqual([
    [35, 'Verse 80'], [25, 'Verse 2'], [24, 'Verse 223'], [23, 'Verse 122'],
    [22, 'Verse 118'], [14, 'Verse 204'], [11, 'Verse 81'], [10, 'Verse 251'],
    [9, 'Verse 276'], [6, 'Verse 348'], [5, 'Verse 100'], [3, 'Verse 282'],
    [2, 'Verse 277'], [1, 'Verse 5'],
  ]);
  expect(savedVerses([25, 27], true).map(v => v.verseNumber)).toEqual(['Verse 2']);
  expect(savedVerses(old, false)).toEqual([]);
});

test('new and old bookmarks coexist in save order', () => {
  const newVerse = verses.find(v => v.verseNumber === 'Verse 62')!;
  expect(newVerse.id).toBeGreaterThan(50);
  expect(savedVerses([25, 27, newVerse.id], true).map(v => v.verseNumber))
    .toEqual(['Verse 62', 'Verse 2']);
  expect(savedVerses(verses.map(v => v.id), true)).toEqual([...verses].reverse());
});
