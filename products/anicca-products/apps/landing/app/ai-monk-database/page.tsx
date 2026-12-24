import profileImages from '../../public/assets/ai-monk-profiles/profiles.json';
import database from '../../public/data/ai-monk-avatar-database-2026.json';
import AiMonkDatabase from '@/components/AiMonkDatabase';
import { MediaFooter, MediaNav } from '@/components/blog/OwnedMedia';
import type { AiMonkAccount } from '@/lib/ai-monk-directory.mjs';
import JsonLd from '@/components/JsonLd';

export const metadata = {
  title: 'AI Monk Database | Anicca',
  description:
    'Explore monk profiles and research candidates, including evidence-reviewed video avatars like Yang Mun. Compare followers, sampled video views, products, and reported revenue, with dates and sources.',
  openGraph: { title: 'AI Monk Database', images: ['https://aniccaai.com/assets/ai-monk-profiles/yang-mun-youtube.jpg'] },
  twitter: { card: 'summary_large_image', title: 'AI Monk Database', images: ['https://aniccaai.com/assets/ai-monk-profiles/yang-mun-youtube.jpg'] },
  alternates: { canonical: 'https://aniccaai.com/ai-monk-database', types: { 'application/rss+xml': 'https://aniccaai.com/feed.xml' } },
};

export default function AiMonkDatabasePage() {
  return (
    <main className="min-h-screen bg-stone-50 pb-10 font-sans text-[#24251f]">
      <MediaNav />
      <JsonLd
        data={{
          "@context": "https://schema.org",
          "@graph": [
            { "@type": "WebPage", url: "https://aniccaai.com/ai-monk-database", name: "What is the AI Monk Database?", dateModified: "2026-11-29" },
            {
              "@type": "FAQPage",
              mainEntity: [
                {
                  "@type": "Question",
                  name: "What is the AI Monk Database?",
                  acceptedAnswer: {
                    "@type": "Answer",
                    text: "The AI Monk Database is Anicca’s public directory of monk profiles and research candidates, including evidence-reviewed video avatars such as Yang Mun. It is built so a reader can compare followers, sampled video views, products and reported revenue, each with a date and a source. A figure without a date is not a claim we want repeated.",
                  },
                },
                {
                  "@type": "Question",
                  name: "Is the AI Monk Database a ranking of the best AI monks?",
                  acceptedAnswer: {
                    "@type": "Answer",
                    text: "No. It is a research directory, not a contest. Rows can be incomplete, and reported revenue is only as good as the cited source. Use the dates and sources on the page, and treat the database as a starting point for checking, not as a finished league table.",
                  },
                },
              ],
            },
          ],
        }}
      />
      <section className="mx-auto max-w-[760px] px-5 pb-8 pt-10 font-sans text-[#24251f] sm:px-8">
        <h1 className="text-3xl font-semibold tracking-tight">What is the AI Monk Database?</h1>
        <p className="mt-4 text-base leading-7">
          <strong>Short answer:</strong> It is Anicca’s public directory of monk profiles and research candidates, including evidence-reviewed video avatars such as Yang Mun. You can compare followers, sampled video views, products and reported revenue, each with a date and a source. A figure without a date is not a claim we want repeated.
        </p>
        <h2 className="mt-8 text-xl font-semibold">Is this a ranking of the best AI monks?</h2>
        <p className="mt-3 text-base leading-7">
          No. It is a research directory, not a contest. Rows can be incomplete, and reported revenue is only as good as the cited source. Use the dates and sources on this page, and treat the database as a starting point for checking, not as a finished league table.
        </p>
        <p className="mt-3 text-sm text-stone-500">Last updated <time dateTime="2026-11-29">November 29, 2026</time>.</p>
      </section>
      <AiMonkDatabase
        accounts={database.accounts as AiMonkAccount[]}
        sources={database.sources}
        sourceCount={database.sources.length}
        updatedAt={database.updated_at}
        profileImages={Object.fromEntries(profileImages.profiles.filter((profile) => profile.local_asset).map((profile) => [profile.account_id, profile.local_asset!]))}
      />
      <div className="mx-auto max-w-[1280px] px-5 sm:px-8"><MediaFooter /></div>
      <p className="mx-auto max-w-[1280px] px-5 pt-4 text-sm sm:px-8"><a href="/about" className="underline">About Anicca</a></p>
    </main>
  );
}
