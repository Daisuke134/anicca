// One hub per business on /blog/c/<key>. Every Life Manager business publishes to /blog, and
// the old shared `project` field lumped LINE stickers and eBook posts under capafy-distribute,
// so the blog read as one undifferentiated stream (2026-10-18). Post URLs never move; the hubs,
// breadcrumbs and same-business related links give each business its own topical cluster.
export const BUSINESSES = {
  manager: {
    label: 'Manager',
    intro: 'Research and working experiments toward Manager: synthetic populations, behavior models and interventions. Our mission is End suffering.',
  },
  research: { label: 'Research', intro: 'Manager is our central research subject: population models, behavior and environments. Explore papers, hypotheses, experiments and measured results, each with its stated evidence.' },
  thankful: {
    label: 'Thankful',
    product: { href: '/thankful', label: 'Explore Thankful' },
    intro: 'Practical gratitude-journaling guides and the Thankful app.',
  },
  'ai-creator-tools': {
    label: 'Capafy Agents',
    intro: 'Hooks, short-form scripts and video ideas from the Capafy agents we build: Hook Lab, TikTok Script Pro and YouTube Script Writer.',
  },
  'line-stickers': {
    label: 'LINE Stickers',
    intro: 'Original LINE sticker sets, the story behind each set and where to get them.',
  },
  'ebook-publishing': {
    label: 'eBook Publishing',
    intro: 'Evidence-backed field notes on building, pricing, and distributing useful books.',
  },
  'ai-monk-avatars': {
    label: 'AI Monk Avatars',
    intro: 'Source-linked case studies and a living directory of AI monk avatars, their creative formats, and visible business models.',
  },
  ebook: {
    label: 'The Anicca Reset (eBook)',
    intro: 'Short readings and practices from The Anicca Reset.',
  },
  'ai-voice-tools': {
    label: 'Labs · Voice & Audio',
    intro: 'Researched comparisons and documented experiments with voice and audio tools. Commercial disclosures remain with each article.',
  },
  anicca: {
    label: 'Anicca iOS',
    product: { href: '/affirmation-app', label: 'Explore the Anicca app' },
    intro: 'The Anicca app, mindfulness and impermanence in everyday life.',
  },
  honne: {
    label: 'Honne',
    product: { href: '/honne', label: 'Explore Honne' },
    intro: 'AI chat analysis for the messages you cannot quite read: paste a chat, see possible tones, and get reply suggestions you can adapt to your own voice.',
  },
  'daily-dhamma': {
    label: 'Daily Dhamma',
    product: { href: '/dailydharma', label: 'Explore Daily Dhamma' },
    intro: 'Reading the Dhammapada one verse at a time: a daily pause, gentle reminders, and bookmarking the verses you want to return to.',
  },
  'sleep-reset': {
    label: 'Sleep Reset',
    product: { href: '/sleepreset', label: 'Explore Sleep Reset' },
    intro: 'Bedtime routines and recovery, explained: the free sleep reset score, bedtime timing, guided breathwork and next-morning steps.',
  },
  'studio-cherie': {
    label: 'STUDIO CHERIE',
    product: { href: '/studio-cherie', label: 'STUDIO CHERIE を見る' },
    intro: '手持ちの服・靴・バッグを写真で整理し、今日のコーデを考えるクローゼット管理アプリ STUDIO CHERIE の使い方と実践メモ。',
  },
  notes: {
    label: 'Build Notes',
    intro: 'How we build and run autonomous agents: engineering notes and experiments.',
  },
};

export function businessOf(slug, project) {
  const s = String(slug || '');
  // Keep the editorial category consistent before the legacy Manager overlay fallback.
  if (/^manager$/i.test(String(project || ''))) return 'research';
  const p = String(project || '').toLowerCase();
  if (p === 'manager') return 'manager';
  if (['ai-mindfulness-2026-05-15', 'ai-responsibility-2026-05-08', 'ai-responsibility-2026-05-08-v2-bemo', 'good-agent-evals-measure-outcomes'].includes(s)) return 'research';
  if (p === 'thankful') return 'thankful';
  if (s.startsWith('line-sticker') || p.includes('line') && p.includes('スタンプ')) return 'line-stickers';
  if (s === 'ebook-publishing-ai-monk-economy-2026' || s.startsWith('ai-monk-avatar-')) return 'ai-monk-avatars';
  if (s.startsWith('ebook-publishing-')) return 'ebook-publishing';
  if (s.startsWith('ebook-')) return 'ebook';
  if (/^(elevenlabs|elevenagents)|ai-voice/.test(s) || /affiliate|ai voice|ai customer support/.test(p)) return 'ai-voice-tools';
  if (p === 'anicca-ios' || ['anicca-ios-2026-05-19-en', 'anicca-ios-2026-05-19-ja'].includes(s)) return 'anicca';
  if (p === 'capafy-distribute' || s.startsWith('capafy-')) return 'ai-creator-tools';
  if (p === 'honne' || s.startsWith('honne-')) return 'honne';
  if (p === 'daily dhamma' || p === 'dailydhamma' || p === 'dhamma quotes' || s.startsWith('daily-dhamma-') || s.startsWith('dailydhamma-')) return 'daily-dhamma';
  if (p === 'sleep reset' || p === 'sleepreset' || s.startsWith('sleep-reset-') || s.startsWith('sleepreset-')) return 'sleep-reset';
  if (p === 'studio cherie' || p === 'studio-cherie' || s.startsWith('studio-cherie-')) return 'studio-cherie';
  return 'notes';
}

// Editorial purpose is separate from a product identity; Manager keeps its existing overlay URL.
export function editorialOf(slug, project) {
  const business = businessOf(slug, project);
  if (business === 'research' || String(project).toLowerCase() === 'manager') return 'Research';
  if (business === 'ai-voice-tools') return 'Labs';
  if (business === 'notes') return 'Build Notes';
  return 'Product guides';
}

export function businessHubPath(key) { return key === 'manager' ? '/blog/manager' : `/blog/c/${key}`; }
