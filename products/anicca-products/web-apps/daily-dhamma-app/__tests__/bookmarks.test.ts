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
