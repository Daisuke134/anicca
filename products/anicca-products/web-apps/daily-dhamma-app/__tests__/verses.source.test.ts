/**
 * Every verse shown as the Dhammapada must be in the Dhammapada. Fifty sayings were labelled as verses, and many were
 * modern quotes that the Buddha never said (2026-12-28). The fixture is F. Max Müller's translation (1881, public domain),
 * copied from https://www.gutenberg.org/ebooks/2017.
 */
import { getAllVerses } from '../data/verses';
import muller from './fixtures/dhammapada-muller-1881.json';

const LAST_VERSE = [20, 32, 43, 59, 75, 89, 99, 115, 128, 145, 156, 166, 178, 196, 208, 220, 234, 255, 272, 289, 305, 319, 333, 359, 382, 423];
const letters = (text: string) =>
  text.replace(/\([^)]*\)/g, ' ').replace(/[^A-Za-z ]/g, ' ').replace(/\s+/g, ' ').trim().toLowerCase();

describe('Verse sources', () => {
  test.each(getAllVerses())('verse $id is in the Dhammapada, under its own number', verse => {
    const n = Number(verse.verseNumber.replace('Verse ', ''));
    const original = (muller as Record<string, string>)[String(n)];
    expect(verse.source).toBe('Dhammapada');
    expect(original).toBeDefined();
    expect(letters(original)).toContain(letters(verse.text));
    const chapter = LAST_VERSE.findIndex(last => n <= last) + 1;
    expect(verse.chapter.startsWith(`Chapter ${chapter} (`)).toBe(true);
  });

  test('no verse is shown twice', () => {
    expect(new Set(getAllVerses().map(v => v.verseNumber)).size).toBe(getAllVerses().length);
  });
});
