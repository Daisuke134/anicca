export function renderManagerMarkdown(markdown: string): string;
export function managerShareMetadata(post: { project: string; slug: string; title: string; description?: string; date: string; lang?: string; markdown: string }): import("next").Metadata;
export function blogPairLanguages(slug: string, slugs: string[]): { en: string; ja: string; "x-default": string } | null;
export function blogPairAlternates(slug: string, slugs: string[]): { languages?: { en: string; ja: string; "x-default": string } };
