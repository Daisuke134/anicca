'use client';

import Link from 'next/link';
import { useEffect, useState } from 'react';

type L = { en: string; ja: string };
type Result = { model: string; score: number; n?: number; note?: string };
type Figure = { src: string; alt: L; caption: L };
type Data = {
  status: 'pending' | 'published';
  updated_at: string;
  title: L;
  question: L;
  method: L;
  metric: L;
  results: Result[];
  figures: Figure[];
  caveats: { en: string[]; ja: string[] };
  source_url?: string;
};

const UI = {
  en: {
    pending: 'Results are not in yet. This page fills in automatically the moment the benchmark data is added, with the chart, the method and the caveats. Nothing is estimated here.',
    method: 'Method',
    metric: 'Metric',
    results: 'Results',
    caveats: 'Caveats',
    source: 'Source data',
    updated: 'Data updated',
    back: '← Research',
    other: '日本語',
    otherHref: '/research/model-comparison/ja',
  },
  ja: {
    pending: '結果はまだ出ていません。ベンチマークのデータが追加された時点で、図・方法・注意点がこのページに自動で表示されます。ここでは何も推定していません。',
    method: '方法',
    metric: '指標',
    results: '結果',
    caveats: '注意点',
    source: '元データ',
    updated: 'データ更新',
    back: '← リサーチ',
    other: 'EN',
    otherHref: '/research/model-comparison',
  },
} as const;

export default function ModelComparisonBody({ lang }: { lang: 'en' | 'ja' }) {
  const u = UI[lang];
  const [d, setD] = useState<Data | null>(null);
  useEffect(() => {
    fetch('/research/model-comparison.json', { cache: 'no-store' }).then((r) => r.json()).then(setD).catch(() => setD(null));
  }, []);
  const results = (d?.results || []).slice().sort((a, b) => b.score - a.score);
  const max = Math.max(1, ...results.map((r) => r.score));
  const live = d?.status === 'published' && results.length > 0;
  return (
    <main className="min-h-screen bg-[#fffdf8] text-[#1d1b18]">
      <header className="flex items-center justify-between border-b border-[#e8e2d6] px-6 py-4 md:px-10">
        <Link href="/research" className="text-sm font-bold">{u.back}</Link>
        <Link href={u.otherHref} className="text-sm font-bold text-[#e0452b]">{u.other}</Link>
      </header>
      <article className="mx-auto max-w-3xl px-6 py-14">
        <h1 className="text-4xl font-extrabold leading-tight md:text-6xl">{d?.title[lang] || (lang === 'en' ? 'Model comparison benchmark' : 'モデル比較ベンチマーク')}</h1>
        <p className="mt-6 text-lg leading-relaxed text-[#3a362f]">{d?.question[lang]}</p>
        {!live ? (
          <p className="mt-10 rounded-2xl border border-[#e8e2d6] bg-white p-6 leading-relaxed text-[#3a362f]">{u.pending}</p>
        ) : (
          <>
            {d?.method[lang] ? (<><h2 className="mt-12 text-2xl font-extrabold">{u.method}</h2><p className="mt-3 leading-relaxed text-[#3a362f]">{d.method[lang]}</p></>) : null}
            {d?.metric[lang] ? (<><h2 className="mt-10 text-2xl font-extrabold">{u.metric}</h2><p className="mt-3 leading-relaxed text-[#3a362f]">{d.metric[lang]}</p></>) : null}
            <h2 className="mt-12 text-2xl font-extrabold">{u.results}</h2>
            <svg role="img" aria-label={u.results} viewBox={`0 0 640 ${results.length * 40 + 10}`} className="mt-4 w-full">
              {results.map((r, i) => (
                <g key={r.model} transform={`translate(0 ${i * 40 + 5})`}>
                  <text x="0" y="22" fontSize="14" fontWeight="700" fill="#1d1b18">{r.model}</text>
                  <rect x="200" y="6" width={Math.max(2, (r.score / max) * 360)} height="24" rx="4" fill="#e0452b" />
                  <text x={200 + Math.max(2, (r.score / max) * 360) + 8} y="24" fontSize="14" fill="#1d1b18">{r.score}{r.n ? ` (n=${r.n})` : ''}</text>
                </g>
              ))}
            </svg>
            {(d?.figures || []).map((f) => (
              <figure key={f.src} className="mt-10">
                {/* eslint-disable-next-line @next/next/no-img-element */}
                <img src={f.src} alt={f.alt[lang]} className="w-full rounded-xl border border-[#e8e2d6]" />
                <figcaption className="mt-2 text-sm text-[#5a554b]">{f.caption[lang]}</figcaption>
              </figure>
            ))}
            {(d?.caveats[lang] || []).length ? (<><h2 className="mt-12 text-2xl font-extrabold">{u.caveats}</h2><ul className="mt-3 list-disc pl-6 leading-relaxed text-[#3a362f]">{d!.caveats[lang].map((c) => <li key={c}>{c}</li>)}</ul></>) : null}
            {d?.source_url ? <p className="mt-8 text-sm"><a className="font-bold underline" href={d.source_url}>{u.source} →</a></p> : null}
          </>
        )}
        <p className="mt-12 text-xs text-[#5a554b]">{u.updated}: {d?.updated_at}</p>
      </article>
    </main>
  );
}
