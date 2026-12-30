import { getAllVerses, type Verse } from '../data/verses';

export function savedVerses(ids: readonly number[], isPremium: boolean): Verse[] {
  if (!isPremium) return [];
  const verses = getAllVerses();
  return [...ids].reverse()
    .map(id => verses.find(verse => verse.id === id))
    .filter((verse): verse is Verse => verse !== undefined);
}
