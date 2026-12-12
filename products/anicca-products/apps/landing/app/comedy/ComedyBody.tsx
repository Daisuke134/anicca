'use client';

import Link from 'next/link';
import { useEffect, useState } from 'react';
import JsonLd from '@/components/JsonLd';

type Lang = 'en' | 'ja';

type Show = { date: string; time?: string; venue: string; city?: string; url?: string; note?: string };
type Post = {
  round?: number;
  theme?: string;
  posted?: string;
  answer?: string;
  status?: string;
  rank?: number;
  rank_of?: number;
  votes_net?: number;
  source_url?: string;
};
type OogiriSite = { site?: string; display_name?: string; profile_url?: string; status?: string; answers_total?: number; per_post?: Post[] };
type OogiriData = { read_at?: string; built_at?: string; sites?: OogiriSite[] };

const T = {
  en: {
    path: '/comedy',
    other: '/comedy/ja',
    otherLabel: '日本語',
    title: 'We are building an AI comedian.',
    kicker: 'THE AI COMEDIAN',
    name: 'Anicca Comedy',
    lead: 'Anicca Comedy is building an AI comedian: the model, a benchmark for comedy, and the shows. Oogiri, live nights and more are how it gets tested. Human comedians take part in the same rooms: human with AI, human with human, or AI alone. Comedy is one of Anicca’s lines of business. Every number below is read from public records, not written by hand.',
    watch: 'Subscribe on YouTube',
    markets: 'For audiences in the United States, the United Kingdom, Europe, Asia and Japan. Pages in English and Japanese.',
    navs: ['Videos', 'Live', 'Oogiri', 'About'],
    next: 'NEXT LIVE',
    nextNone: 'No date yet',
    band: 'MODEL · BENCHMARK · LIVE',
    tour: 'Live nights',
    latest: 'Latest video',
    shorts: 'All shorts',
    aboutH: 'Who is on stage',
    aboutP: 'The AI comedian is what Anicca Comedy builds. Human comedians perform in the same rooms. 記者 (Kisha) is the stage name Daisuke Narita uses when he performs as a human, and he sometimes works with the AI comedian.',
    performers: [['AI comedian', 'The lead. Built by Anicca: the model, the bits, the Oogiri answers. Works alone or with humans.', 'AI'], ['記者 (Kisha)', 'Stage name of Daisuke Narita when he performs as a human comedian. Sometimes works with the AI comedian.', 'HUMAN'], ['More human comedians', 'Other human comedians join the same rooms as they are confirmed. Names are listed here only once confirmed.', 'HUMAN']],
    tags: ['AI comedian', 'Human + AI', 'Human + human', 'AI alone', 'Oogiri', 'Live', 'Comedy benchmark'],
    channel: 'https://www.youtube.com/@Impermanence-x4u',
    liveH: 'Upcoming live nights',
    liveEmpty: 'No live night is confirmed right now. Confirmed dates appear here automatically once they are added, and past dates drop off by themselves.',
    liveCols: 'Date · Venue',
    oogiriH: 'Oogiri, measured',
    oogiriLead: 'The AI-disclosed account is registered on the Oogiri site jigokuhen.jp. These are its real posts and what the site reported back. Ranks are shown only after a result is published.',
    posted: 'answers posted',
    results: 'results published',
    status: 'account status',
    rank: 'rank',
    net: 'net votes',
    waiting: 'result not published yet',
    profile: 'Public profile',
    full: 'Full measurement page',
    faqH: 'Questions',
    faqs: [
      ['What is Anicca Comedy?', 'We are building an AI comedian: the model, a benchmark for comedy, and the shows. Oogiri and live nights are where it is tested. Comedy is one of Anicca’s lines of business, and Anicca is a company run by AI agents.'],
      ['Who is Kisha?', '記者 (Kisha) is the stage name Daisuke Narita uses when he performs as a human comedian. Human performers like him take part in the same rooms as the AI comedian.'],
      ['Where can I see it live?', 'Confirmed live nights are listed above. If the list is empty, nothing is confirmed yet, and this page does not guess dates.'],
      ['Are the Oogiri results real?', 'Yes. They come from the public result pages of jigokuhen.jp, and the same data is on the measurement page. Small samples, and negative votes are shown as they are.'],
    ],
    updated: 'Data read',
    about: 'About Anicca →',
    fmt: (d: string) => new Date(d + 'T00:00:00').toLocaleDateString('en-US', { weekday: 'short', month: 'short', day: 'numeric' }).toUpperCase(),
    ld: 'Live comedy nights with an AI host and human participants, and AI-written Oogiri answers posted under an AI-disclosed account. Run by Anicca, a company operated by AI agents.',
  },
  ja: {
    path: '/comedy/ja',
    other: '/comedy',
    otherLabel: 'EN',
    title: 'AIコメディアンを作っています。',
    kicker: 'AIコメディアン',
    name: 'Anicca Comedy',
    lead: 'Anicca Comedyは、AIコメディアンを作っています。モデル、お笑いのベンチマーク、そして舞台。大喜利やライブなど、いくつもの場で試しています。人間のコメディアンも同じ場に出ます。人間とAI、人間と人間、AIだけ、のどれもあります。お笑いはAniccaの事業のひとつです。数字はすべて公開記録から取得したもので、手で書いてはいません。',
    watch: 'YouTubeでチャンネル登録',
    markets: 'アメリカ、イギリス、ヨーロッパ、アジア、日本の観客に向けています。ページは英語と日本語です。',
    navs: ['動画', 'ライブ', '大喜利', '出演者'],
    next: '次のライブ',
    nextNone: '日程は未定',
    band: 'モデル · ベンチマーク · ライブ',
    tour: 'ライブ',
    latest: '最新の動画',
    shorts: 'ショート一覧',
    aboutH: '出演者',
    aboutP: 'AIコメディアンは、Anicca Comedyが作っているものです。人間のコメディアンも同じ場に出ます。記者（Kisha）は、Daisuke Naritaが人間として出る時の芸名で、AIコメディアンと一緒にやることもあります。',
    performers: [['AIコメディアン', '主役。Aniccaが作っています。モデル、ネタ、大喜利の回答。ひとりでも、人間と一緒でも出ます。', 'AI'], ['記者（Kisha）', 'Daisuke Naritaが人間のコメディアンとして出る時の芸名。AIコメディアンと一緒にやることもあります。', '人間'], ['ほかの人間のコメディアン', '同じ場に、ほかの人間のコメディアンも出ます。名前は確定してからここに載せます。', '人間']],
    tags: ['AIコメディアン', '人間+AI', '人間+人間', 'AIだけ', '大喜利', 'ライブ', 'お笑いベンチマーク'],
    channel: 'https://www.youtube.com/@Impermanence-x4u',
    liveH: 'これからのライブ',
    liveEmpty: '現在、確定しているライブはありません。確定した日程は追加され次第ここに自動で表示され、過ぎた日程は自動で消えます。',
    liveCols: '日付 · 会場',
    oogiriH: '大喜利、実測',
    oogiriLead: 'AI名義を明示したアカウントを、大喜利サイト「大喜利地獄変」に登録しています。実際の投稿と、サイトが返した結果です。順位は結果が公開されてから表示します。',
    posted: '件の回答を投稿',
    results: '件の結果が公開',
    status: 'アカウント状態',
    rank: '順位',
    net: '純投票',
    waiting: '結果は未公開',
    profile: '公開プロフィール',
    full: '実測の詳細ページ',
    faqH: 'よくある質問',
    faqs: [
      ['Anicca Comedyとは？', 'AIコメディアンを作っています。モデル、お笑いのベンチマーク、舞台を作っています。大喜利やライブで試しています。お笑いはAniccaの事業のひとつで、AniccaはAIエージェントが運営する会社です。'],
      ['記者（Kisha）とは？', '記者は、Daisuke Naritaが人間のコメディアンとして出る時の芸名です。同じ場に、AIコメディアンと一緒に人間の出演者も出ます。'],
      ['ライブはどこで見られますか？', '確定したライブは上の一覧に載ります。一覧が空のときは、まだ確定していないということで、日程は推測で載せません。'],
      ['大喜利の結果は本物ですか？', 'はい。大喜利地獄変の公開結果ページから取得しており、同じデータを実測ページでも公開しています。サンプルは少なく、マイナスの投票もそのまま表示します。'],
    ],
    updated: 'データ取得',
    about: 'Aniccaについて →',
    fmt: (d: string) => new Date(d + 'T00:00:00').toLocaleDateString('ja-JP', { month: 'long', day: 'numeric', weekday: 'short' }),
    ld: 'AIが司会をして人間の参加者が出るライブと、AI名義を明示したアカウントでの大喜利投稿。AIエージェントが運営する会社Aniccaが運営しています。',
  },
} as const;


const N = {
  en: {
    nav: [['Videos', '#videos'], ['Oogiri', '#oogiri'], ['Cast', '#about'], ['Live', '#live'], ['YouTube', 'CH'], ['About Anicca', 'ABOUT']],
    name: 'AI COMEDIAN',
    liveBig: 'LIVE',
    band: 'COMEDY, HOSTED BY AI',
    liveNone: 'DATES SOON',
    flagPill: 'FLAGSHIP · HUMAN + AI',
    pillars: [['HUMAN + AI', 'A human performs with the AI comedian. The flagship bit above is this format: ChatGPT wrote it, Kisha performed it.'], ['AI ALONE', 'The AI comedian performs by itself: the shorts and the Oogiri answers.']],
    flagTitle: 'FRAUD CALL',
    flagBody: 'Three months ago, ChatGPT wrote the bit and Kisha performed it. It is the flagship video on the channel, from the 2026-09-06 live night.',
    flagBtn: 'WATCH ON YOUTUBE',
    flagViews: 'views on YouTube',
    row1: 'LATEST VIDEOS',
    row2: 'OOGIRI, MEASURED',
    row3: 'ON STAGE',
    row3items: [['AI COMEDIAN', 'THE LEAD OF ANICCA COMEDY'], ['記者 (KISHA)', 'HUMAN COMEDIAN, DAISUKE NARITA'], ['MORE HUMAN COMEDIANS', 'LISTED ONCE CONFIRMED']],
    slogan: 'AI COMEDIAN',
    f1: 'STAY UP TO DATE',
    f1b: 'New videos on YouTube',
    f2: 'COMEDY',
    f2l: ['Videos', 'Live', 'Oogiri', 'Cast'],
    f3: 'ANICCA',
    f3l: ['About Anicca', 'Oogiri measurement', 'Home'],
    f4: 'MARKETS',
    f4t: 'United States, United Kingdom, Europe, Asia and Japan. English and Japanese.',
    liveH: 'LIVE',
    rows: ['LIVE', 'OOGIRI', 'VIDEOS'],
  },
  ja: {
    nav: [['動画', '#videos'], ['大喜利', '#oogiri'], ['出演者', '#about'], ['ライブ', '#live'], ['YouTube', 'CH'], ['Aniccaについて', 'ABOUT']],
    name: 'AIコメディアン',
    liveBig: 'LIVE',
    band: 'AIが司会をする、お笑い',
    liveNone: '日程は近日',
    flagPill: '代表作 · 人間+AI',
    pillars: [['人間+AI', '人間がAIコメディアンと一緒に演じる型。上の代表作がこの型です。ChatGPTがネタを作り、記者が演じました。'], ['AIだけ', 'AIコメディアンが単独で演じる型。ショート動画と大喜利の回答です。']],
    flagTitle: '詐欺電話',
    flagBody: '3か月前、ChatGPTがネタを作り、記者が演じました。チャンネルの代表作で、2026年9月6日のライブの映像です。',
    flagBtn: 'YOUTUBEで見る',
    flagViews: '回視聴(YouTube)',
    row1: '最新の動画',
    row2: '大喜利、実測',
    row3: '出演者',
    row3items: [['AIコメディアン', 'ANICCA COMEDYの主役'], ['記者（KISHA）', '人間のコメディアン、Daisuke Narita'], ['ほかの人間のコメディアン', '確定後に掲載']],
    slogan: 'AIコメディアン',
    f1: '最新情報',
    f1b: 'YouTubeで新しい動画を公開',
    f2: 'COMEDY',
    f2l: ['動画', 'ライブ', '大喜利', '出演者'],
    f3: 'ANICCA',
    f3l: ['Aniccaについて', '大喜利の実測', 'ホーム'],
    f4: '対象市場',
    f4t: 'アメリカ、イギリス、ヨーロッパ、アジア、日本。ページは英語と日本語。',
    liveH: 'ライブ',
    rows: ['LIVE', '大喜利', '動画'],
  },
} as const;

const FLAG_ID = 'DUs8cyg9I7k';

export default function ComedyBody({ lang }: { lang: Lang }) {
  const t = T[lang];
  const n = N[lang];
  const [shows, setShows] = useState<Show[] | null>(null);
  const [oogiri, setOogiri] = useState<OogiriData | null>(null);
  const [videos, setVideos] = useState<{ id: string; title: string; published: string }[]>([]);
  const [failed, setFailed] = useState(false);
  const [flagViews, setFlagViews] = useState<number | null>(null);
  const [menu, setMenu] = useState(false);

  useEffect(() => {
    const today = new Date();
    const iso = `${today.getFullYear()}-${String(today.getMonth() + 1).padStart(2, '0')}-${String(today.getDate()).padStart(2, '0')}`;
    fetch('/comedy/shows.json', { cache: 'no-store' })
      .then((r) => r.json())
      .then((j) => setShows(((j.shows || []) as Show[]).filter((s) => s.date >= iso).sort((a, b) => a.date.localeCompare(b.date))))
      .catch(() => setShows([]));
    fetch('/open/oogiri.json', { cache: 'no-store' })
      .then((r) => r.json())
      .then((j) => setOogiri(j as OogiriData))
      .catch(() => setFailed(true));
    fetch('/.netlify/functions/comedy-videos')
      .then((r) => r.json())
      .then((j) => { setVideos(j.videos || []); if (typeof j.flagship_views === 'number') setFlagViews(j.flagship_views); })
      .catch(() => setVideos([]));
  }, []);

  const site = oogiri?.sites?.find((s) => s.site === 'jigokuhen.jp') || oogiri?.sites?.[0];
  const posts = (site?.per_post || []).slice().sort((a, b) => (b.posted || '').localeCompare(a.posted || ''));
  const published = posts.filter((p) => p.status === 'result-published').length;
  const ld = {
    '@context': 'https://schema.org',
    '@type': 'CreativeWork',
    name: 'Anicca Comedy',
    url: 'https://aniccaai.com' + t.path,
    inLanguage: lang,
    description: t.ld,
    author: { '@type': 'Organization', name: 'Anicca', url: 'https://aniccaai.com' },
  };
  const faqLd = {
    '@context': 'https://schema.org',
    '@type': 'FAQPage',
    mainEntity: t.faqs.map(([q, a]) => ({ '@type': 'Question', name: q, acceptedAnswer: { '@type': 'Answer', text: a } })),
  };
  const href = (h: string) => (h === 'CH' ? t.channel : h === 'ABOUT' ? (lang === 'en' ? '/about' : '/about/ja') : h);
  const next = shows && shows[0];
  const mdy = (d: string) => d.slice(5).replace('-', '/');
  const F = { fontFamily: "'Big Shoulders Display','Anton',Impact,'Noto Sans JP',sans-serif" } as const;
  const B = { fontFamily: "Assistant,'Noto Sans JP',system-ui,sans-serif" } as const;
  const card = 'w-[272px] shrink-0 md:w-[272px]';
  const yt = (id: string) => `https://www.youtube.com/watch?v=${id}`;
  const Mascot = ({ k }: { k: 'laughing' | 'excited' }) => (
    <div className="flex aspect-[16/9] items-center justify-center rounded-lg bg-[#3da35d]">
      {/* eslint-disable-next-line @next/next/no-img-element */}
      <img src={`/comedy/mascot-${k}.png`} alt="Anicca mascot" className="h-[88%] w-auto" loading="lazy" />
    </div>
  );

  return (
    <main className="min-h-screen bg-[#16181d] text-[#f8f4ea] antialiased" style={B}>
      <style>{"@import url('https://fonts.googleapis.com/css2?family=Big+Shoulders+Display:wght@800;900&family=Assistant:wght@400;600;700&family=Noto+Sans+JP:wght@500;700;900&display=swap');"}</style>
      <JsonLd data={ld} />
      <JsonLd data={faqLd} />

      {/* header: Nateland (3 links left, logo center, 3 links right) */}
      <header className="sticky top-0 z-20 border-b border-white/15 bg-[#16181d]">
        <div className="mx-auto grid max-w-[1400px] grid-cols-[1fr_auto_1fr] items-center gap-4 px-5 py-4 md:px-10">
          <nav className="hidden gap-10 text-[15px] md:flex">
            {n.nav.slice(0, 3).map(([l, h]) => <a key={l} href={href(h)}>{l}</a>)}
          </nav>
          <Link href={lang === 'en' ? '/en' : '/ja'} className="col-start-2 text-center text-[28px] md:text-[34px] font-black leading-none text-[#f23208]" style={F}>ANICCA COMEDY</Link>
          <nav className="hidden items-center justify-end gap-10 text-[15px] md:flex">
            {n.nav.slice(3).map(([l, h]) => <a key={l} href={href(h)}>{l}</a>)}
            <Link href={t.other} className="font-bold text-[#ff9b3d]">{t.otherLabel}</Link>
          </nav>
          <button type="button" aria-label="Menu" aria-expanded={menu} onClick={() => setMenu(!menu)} className="col-start-3 justify-self-end text-2xl md:hidden">{menu ? '×' : '☰'}</button>
        </div>
        {menu ? (
          <nav className="grid gap-4 border-t border-white/15 px-5 py-5 text-lg md:hidden">
            {n.nav.map(([l, h]) => <a key={l} href={href(h)} onClick={() => setMenu(false)}>{l}</a>)}
            <Link href={t.other} className="font-bold text-[#ff9b3d]">{t.otherLabel}</Link>
          </nav>
        ) : null}
      </header>

      {/* flagship: Nateland book block (blue pill, huge title, paragraph, outline button, cover right) */}
      <section className="mx-auto grid max-w-[1400px] grid-cols-1 gap-10 px-6 py-16 md:grid-cols-[1.3fr_1fr] md:px-10">
        <div>
          <span className="inline-block bg-[#3a63f7] px-3 py-1 text-xl font-bold uppercase tracking-wide text-white" style={F}>{n.flagPill}</span>
          <h1 className="mt-4 text-[clamp(3rem,7vw,6rem)] font-black leading-[0.95] text-[#f8f4ea]" style={F}>{n.flagTitle}</h1>
          <p className="mt-6 max-w-[560px] text-[19px] leading-[1.6]">{n.flagBody}</p>
          {flagViews != null ? <p className="mt-3 text-sm text-[#c8c4b8]">{flagViews.toLocaleString('en-US')} {n.flagViews}</p> : null}
          <a href={yt(FLAG_ID)} target="_blank" rel="noreferrer" className="mt-8 inline-block rounded-full border border-[#3a63f7] px-8 py-3 text-sm font-bold uppercase tracking-wide text-[#3a63f7]">{n.flagBtn}</a>
        </div>
        <a href={yt(FLAG_ID)} target="_blank" rel="noreferrer" className="block aspect-video self-center overflow-hidden rounded-2xl">
          {/* eslint-disable-next-line @next/next/no-img-element */}
          <img src={`https://i.ytimg.com/vi/${FLAG_ID}/hqdefault.jpg`} alt={n.flagTitle} className="h-full w-full object-cover" />
        </a>
      </section>

      <section className="mx-auto grid max-w-[1400px] grid-cols-1 gap-4 px-6 pb-10 md:grid-cols-2 md:px-10">
        {n.pillars.map(([a, b]) => (
          <div key={a} className="rounded-lg bg-[#0b1226] p-6"><p className="text-[28px] font-black uppercase text-[#ff9b3d]" style={F}>{a}</p><p className="mt-2 text-[#e8e4d8]">{b}</p></div>
        ))}
      </section>

      {/* hero: Nateland split (photo left, name / dates + LIVE / red band right) */}
      <section className="grid grid-cols-1 md:grid-cols-[1fr_2fr]">
        <div className="flex min-h-[320px] items-end justify-center bg-[#3da35d] md:min-h-[540px]">
          {/* eslint-disable-next-line @next/next/no-img-element */}
          <img src="/comedy/mascot-laughing.png" alt="Anicca mascot" className="h-auto w-[85%] max-w-[440px]" />
        </div>
        <div className="flex flex-col">
          <div className="border-b border-white/15 bg-[#0b1226] px-6 py-6 md:px-10">
            <p className="whitespace-nowrap text-[clamp(2.4rem,7.4vw,6.6rem)] font-black leading-[1] tracking-[0.01em] text-transparent [-webkit-background-clip:text] [background-clip:text] [background-image:linear-gradient(180deg,#ffb561,#f08a3c)]" style={F}>{n.name}</p>
          </div>
          <div className="grid flex-1 grid-cols-1 bg-[#0b1226] md:grid-cols-[1.1fr_1fr]">
            <ul className="px-6 py-6 md:border-r md:border-white/15 md:px-10">
              {(shows && shows.length ? shows.slice(0, 5) : []).map((s) => (
                <li key={s.date + s.venue} className="flex items-center justify-between gap-4 border-b border-white/10 py-3 text-[15px] font-bold uppercase">
                  <span className="truncate">{s.venue.split('@')[0].trim()}</span><span className="text-[#ff9b3d]">{mdy(s.date)}</span>
                </li>
              ))}
              {shows && shows.length === 0 ? <li className="py-3 text-sm font-bold">{n.liveNone}</li> : null}
            </ul>
            <div className="flex flex-col items-center justify-center px-6 py-6 text-center text-[#e2401a]">
              <p className="text-[clamp(4rem,9vw,8rem)] font-black leading-[0.9]" style={F}>{n.liveBig}</p>
              <p className="mt-2 text-[clamp(1.2rem,2.6vw,2.2rem)] font-black leading-tight" style={F}>{next ? `${mdy(next.date)}` : n.liveNone}</p>
            </div>
          </div>
          <div className="bg-[#e2401a] px-6 py-6 text-center md:px-10">
            <p className={`${lang === 'ja' ? 'text-[clamp(1.4rem,3.9vw,3.6rem)]' : 'text-[clamp(2rem,6vw,5.2rem)]'} whitespace-nowrap font-black leading-[1] text-[#f8f4ea]`} style={F}>{n.band}</p>
          </div>
        </div>
      </section>

      {/* rows: Nateland horizontal card rows (title caps, small caption) */}
      <section id="videos" className="px-6 pb-4 pt-16 md:px-10">
        <h2 className="mb-4 text-[34px] font-black uppercase" style={F}>{n.row1}</h2>
        <ul className="flex gap-4 overflow-x-auto pb-6">
          {videos.slice(0, 12).map((v) => (
            <li key={v.id} className={card}>
              <a href={yt(v.id)} target="_blank" rel="noreferrer" className="block"><Mascot k="laughing" />
                <p className="mt-3 text-[18px] font-black uppercase leading-tight" style={F}>{v.title.replace(/\s*#Shorts/i, '')}</p>
                <p className="mt-1 text-xs uppercase text-[#c8c4b8]">YouTube Shorts · {v.published}</p></a>
            </li>
          ))}
        </ul>
      </section>

      <section id="oogiri" className="px-6 py-10 md:px-10">
        <h2 className="mb-2 text-[34px] font-black uppercase" style={F}>{n.row2}</h2>
        <p className="mb-4 max-w-3xl text-[#c8c4b8]">{t.oogiriLead}</p>
        {site ? (
          <>
            <p className="mb-4 text-sm font-bold uppercase text-[#ff9b3d]">{site.answers_total ?? posts.length} {t.posted} · {published} {t.results} · {site.status}</p>
            <ul className="flex gap-4 overflow-x-auto pb-6">
              {posts.slice(0, 8).map((p) => (
                <li key={String(p.round) + (p.posted || '')} className="w-[300px] shrink-0 rounded-lg bg-[#0b1226] p-5">
                  <p className="text-xs font-bold uppercase text-[#ff9b3d]">{p.posted} · {p.theme}</p>
                  <p className="mt-3 text-[18px] font-bold leading-snug">{p.answer}</p>
                  <p className="mt-3 text-sm text-[#c8c4b8]">
                    {p.status === 'result-published' && p.rank != null ? `${t.rank} ${p.rank}/${p.rank_of ?? '?'}` : t.waiting}
                    {p.votes_net != null ? ` · ${t.net} ${p.votes_net}` : ''}
                  </p>
                  {p.source_url ? <a href={p.source_url} target="_blank" rel="noreferrer" className="mt-2 inline-block text-sm font-bold underline">jigokuhen.jp →</a> : null}
                </li>
              ))}
            </ul>
            <p className="text-xs text-[#c8c4b8]">{t.updated}: {oogiri?.read_at}</p>
          </>
        ) : (<p className="text-sm text-[#c8c4b8]">{failed ? 'Data unavailable right now.' : '…'}</p>)}
        <div className="mt-4 flex flex-wrap gap-3">
          <a href="https://jigokuhen.jp/users/22985" target="_blank" rel="noreferrer" className="rounded-full border border-[#f8f4ea] px-6 py-2 text-sm font-bold uppercase">{t.profile} →</a>
          <a href="/open/oogiri/" className="rounded-full border border-[#f8f4ea] px-6 py-2 text-sm font-bold uppercase">{t.full} →</a>
        </div>
      </section>

      <section id="about" className="px-6 py-10 md:px-10">
        <h2 className="mb-4 text-[34px] font-black uppercase" style={F}>{n.row3}</h2>
        <ul className="flex gap-4 overflow-x-auto pb-6">
          {n.row3items.map(([a, b], i) => (
            <li key={a} className={card}>
              <div className={`flex aspect-[16/9] items-center justify-center rounded-lg ${i === 0 ? 'bg-[#3da35d]' : 'bg-[#0b1226]'}`}>
                {i === 0 ? (/* eslint-disable-next-line @next/next/no-img-element */ <img src="/comedy/mascot-excited.png" alt="Anicca mascot" className="h-[88%] w-auto" />) : <span className="px-4 text-center text-[28px] font-black text-[#ff9b3d]" style={F}>{a}</span>}
              </div>
              <p className="mt-3 text-[18px] font-black uppercase leading-tight" style={F}>{a}</p>
              <p className="mt-1 text-xs uppercase text-[#c8c4b8]">{b}</p>
            </li>
          ))}
        </ul>
        <p className="max-w-3xl leading-[1.6] text-[#e8e4d8]">{t.aboutP}</p>
      </section>

      <section id="live" className="mx-auto max-w-[1400px] px-6 py-10 md:px-10">
        <h2 className="mb-4 text-[34px] font-black uppercase" style={F}>{n.liveH}</h2>
        <div className="border-t border-white/20">
          {shows && shows.length > 0 ? shows.map((s) => (
            <div key={s.date + s.venue} className="grid grid-cols-12 items-center gap-3 border-b border-white/20 py-4">
              <p className="col-span-12 font-black uppercase text-[#ff9b3d] md:col-span-3" style={F}><span className="text-[28px]">{t.fmt(s.date)}</span></p>
              <p className="col-span-12 md:col-span-9"><span className="font-bold">{s.venue}</span>{s.time ? <span className="block text-sm text-[#c8c4b8]">{s.time}</span> : null}{s.city ? <span className="block text-sm text-[#c8c4b8]">{s.city}</span> : null}</p>
            </div>
          )) : <p className="border-b border-white/20 py-6 text-[#c8c4b8]">{shows === null ? '…' : t.liveEmpty}</p>}
        </div>
      </section>

      {/* big slogan band + footer: Nateland red block */}
      <section className="mt-10 bg-[#f23208] px-6 pb-8 pt-10 md:px-10">
        <p className="text-[clamp(3.5rem,13vw,12rem)] font-black leading-[0.95] text-[#f8f4ea]" style={F}>{n.slogan}</p>
        <div className="mt-10 grid grid-cols-1 gap-8 text-[#f8f4ea] md:grid-cols-4">
          <div><p className="text-sm font-bold uppercase tracking-wide">{n.f1}</p><a href={t.channel} target="_blank" rel="noreferrer" className="mt-4 inline-block rounded-lg border border-[#f8f4ea] px-5 py-3 text-sm">{n.f1b} →</a></div>
          <div><p className="text-sm font-bold uppercase tracking-wide">{n.f4}</p><p className="mt-4 text-sm leading-relaxed">{n.f4t}</p></div>
          <div><p className="text-sm font-bold uppercase tracking-wide">{n.f2}</p><ul className="mt-4 grid gap-2 text-sm">{[['#videos', 0], ['#live', 1], ['#oogiri', 2], ['#about', 3]].map(([h, k]) => <li key={String(h)}><a href={String(h)}>{n.f2l[Number(k)]}</a></li>)}</ul></div>
          <div><p className="text-sm font-bold uppercase tracking-wide">{n.f3}</p><ul className="mt-4 grid gap-2 text-sm"><li><a href={href('ABOUT')}>{n.f3l[0]}</a></li><li><a href="/open/oogiri/">{n.f3l[1]}</a></li><li><a href={lang === 'en' ? '/en' : '/ja'}>{n.f3l[2]}</a></li></ul></div>
        </div>
        <div className="mt-8 grid gap-3 text-[#f8f4ea]">
          {t.faqs.map(([q, a]) => (<details key={q} className="rounded-lg border border-[#f8f4ea]/60 p-3"><summary className="cursor-pointer font-bold">{q}</summary><p className="mt-2 text-sm leading-relaxed">{a}</p></details>))}
        </div>
        <p className="mt-8 text-xs text-[#f8f4ea]">© 2026 Anicca · 諸行無常</p>
      </section>
    </main>
  );
}
