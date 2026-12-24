/**
 * Every verse shown as Buddhist scripture must be found, word for word, in the passage it cites.
 * The passages in data/scripture-source.json are Bhikkhu Sujato's CC0 translations (SuttaCentral).
 */
import { getAllVerses } from '../data/verses';
import source from '../data/scripture-source.json';

const passages = source.passages as Record<string, { text: string; url: string }>;

describe('Scripture check', () => {
  it('every verse is a verbatim excerpt of the passage it cites', () => {
    const wrong = getAllVerses()
      .filter(v => !passages[v.ref]?.text.includes(v.text))
      .map(v => `${v.id} ${v.ref}`);
    expect(wrong).toEqual([]);
  });

  it('the displayed verse number matches the cited passage', () => {
    getAllVerses().forEach(v => {
      const dhp = v.ref.match(/^dhp(\d+)$/);
      if (dhp) expect(v.verseNumber).toBe(`Verse ${dhp[1]}`);
      else expect(v.chapter.toLowerCase().replace(' ', '')).toBe(v.ref);
    });
  });

  it('no verse is attributed to the Buddha without a text', () => {
    getAllVerses().forEach(v => {
      expect(v.source).not.toBe('Buddha');
      expect(v.chapter).not.toMatch(/Traditional Teaching/);
    });
  });

  it('no verse is repeated', () => {
    const texts = getAllVerses().map(v => v.text);
    expect(new Set(texts).size).toBe(texts.length);
  });
});
