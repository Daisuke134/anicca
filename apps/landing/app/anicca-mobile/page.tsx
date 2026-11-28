/* eslint-disable react/no-unescaped-entities */
import type { Metadata } from 'next';
import Link from 'next/link';
import JsonLd from '@/components/JsonLd';

// GEO (2026-11-25): visible FAQ + FAQPage build-out, following the
// /letter and /tegami pattern — the audit recommended "Add FAQPage
// schema with site FAQs" (page audit 83/100, FAQPage x0 live).
// Every answer is built only from this page's own stated content.
// No price is quoted in the FAQ: this page's CTA section and the
// canonical company price table currently differ, so no price
// claim is added here until that is reconciled upstream.
const FAQS = [
  {
    question: 'What is Anicca?',
    answer:
      'Anicca is an iOS app that sends a single line of kindness - an affirmation, a manifestation prompt, a self-love reminder - at the exact moment your mind starts to spiral. The AI learns which words shift your mood. It is Buddhist-inspired: Anicca means impermanence, and every storm passes.',
  },
  {
    question: 'How does Anicca work?',
    answer:
      'Onboarding asks what you are struggling with, across 13 themes including self-love, anxiety, overthinking, anger, self-doubt, loneliness, procrastination, sleep, and confidence/manifestation. Anicca learns your patterns and sends 1-3 push notifications a day at the moment they hit hardest. Each notification is a single line; tapping it opens a full-screen affirmation card, and thumbs-up/down feedback teaches the AI which words land.',
  },
  {
    question: 'Is Anicca a therapy or medical treatment?',
    answer:
      'No. Anicca is a wellness and self-care app, not a medical treatment, therapy, or diagnosis. Its optional voice sessions listen and reflect, with no advice and no therapy, just presence. If you are struggling, please also reach out to a qualified professional or a local helpline.',
  },
  {
    question: 'Where can I download Anicca, and what does it need?',
    answer:
      'Anicca is free to download on the App Store - search "Daily Affirmations Anicca" - and needs iOS 15 or later. The direct App Store link is apps.apple.com/us/app/daily-affirmations-anicca/id6755129214.',
  },
] as const;

// GEO (2026-11-29): G-DATES parity, following the /enterprise pattern —
// the audit warned "Date only in structured data" (page audit 89/100,
// google_ai 19/20). The WebPage node below carries dateModified
// 2026-11-29, the real date of this page change, and the visible
// "Last updated" line in the footer carries the same date in a
// <time dateTime> element so crawlers can read it.
const aniccaMobilePageLd = {
  '@context': 'https://schema.org',
  '@type': 'WebPage',
  name: 'Anicca - Daily Affirmations · AI Self-Care + Manifestation App',
  url: 'https://aniccaai.com/anicca-mobile',
  dateModified: '2026-11-29',
};

const aniccaMobileFaqLd = {
  '@context': 'https://schema.org',
  '@type': 'FAQPage',
  mainEntity: FAQS.map((f) => ({
    '@type': 'Question',
    name: f.question,
    acceptedAnswer: { '@type': 'Answer', text: f.answer },
  })),
};

// GEO parity (audit 2026-11-23: this page's live HTML had no
// rel="canonical" and no About link; live baseline 35,247 bytes,
// canonical x0, About x0 via pinned-DNS fetch; page audit 78/100
// with google_ai 16/20, G-CANONICAL fail). The canonical is
// this page's own real URL; the RSS type and og:image mirror
// app/layout.tsx (the real /feed.xml and the real app icon,
// 1024x1024, already the Organization logo in public/ai/summary.json).
// Title and description are unchanged, so nothing about the page
// content or its facts changes.
export const metadata: Metadata = {
  title: 'Anicca - Daily Affirmations · AI Self-Care + Manifestation App',
  description:
    'Anicca is an iOS app that delivers AI-personalized daily affirmation cards at the exact moment you need them. Self-love, manifestation, anxiety relief - Buddhist-inspired (Anicca = impermanence). For people healing from self-criticism, burnout, and overthinking.',
  alternates: {
    canonical: 'https://aniccaai.com/anicca-mobile',
    types: { 'application/rss+xml': 'https://aniccaai.com/feed.xml' },
  },
  openGraph: {
    title: 'Anicca - Daily Affirmations · AI Self-Care + Manifestation App',
    description:
      'Anicca is an iOS app that delivers AI-personalized daily affirmation cards at the exact moment you need them. Self-love, manifestation, anxiety relief - Buddhist-inspired (Anicca = impermanence). For people healing from self-criticism, burnout, and overthinking.',
    url: 'https://aniccaai.com/anicca-mobile',
    type: 'website',
    images: [
      {
        url: 'https://aniccaai.com/anicca-app-icon.png',
        width: 1024,
        height: 1024,
        alt: 'Anicca app icon',
      },
    ],
  },
};

export default function Page() {
  return (
    <main className="mx-auto max-w-3xl px-6 py-16 text-foreground leading-relaxed">
      <JsonLd data={aniccaMobilePageLd} />
      <JsonLd data={aniccaMobileFaqLd} />
      <header className="mb-14">
        <p className="mb-3 text-sm uppercase tracking-widest text-muted-foreground">
          Brand brief · Anicca · Mobile App
        </p>
        <h1 className="text-4xl font-bold md:text-6xl">
          Daily Affirmations · AI self-care + manifestation
        </h1>
        <p className="mt-6 text-xl text-muted-foreground">
          Anicca is an iOS app that sends a single line of kindness - an
          affirmation, a manifestation prompt, a self-love reminder - at the
          exact moment your mind starts to spiral. AI learns which words shift
          your mood. Buddhist-inspired (Anicca means impermanence: every storm
          passes).
        </p>
        <p className="mt-6">
          <Link
            href="https://apps.apple.com/us/app/daily-affirmations-anicca/id6755129214?pt=93486075&mt=8&ct=anicca_mobile"
            className="underline"
          >
            App Store: apps.apple.com/us/app/daily-affirmations-anicca/id6755129214
          </Link>
        </p>
      </header>

      <section className="mb-12">
        <h2 className="mb-4 text-2xl font-semibold">One-line pitch</h2>
        <p>
          The first affirmation app where the affirmation finds you. Anicca is
          an AI self-care companion that sends a quiet, beautiful card -
          self-love, manifestation, calm - exactly when self-doubt, anxiety, or
          late-night spirals begin.
        </p>
      </section>

      <section className="mb-12">
        <h2 className="mb-4 text-2xl font-semibold">Category &amp; positioning</h2>
        <ul className="list-disc space-y-1 pl-6">
          <li>App Store category: Health &amp; Fitness · Lifestyle</li>
          <li>
            Subcategory: Daily Affirmations · Self Care · Manifestation ·
            Mindfulness
          </li>
          <li>
            Closest competitors (vibe): I am · Motivation, ThinkUp, Shine,
            Calm, Insight Timer - but proactive, not on-demand
          </li>
          <li>
            Positioning vs competitors: most affirmation apps make you open
            them and read. Anicca arrives WHEN you need it. AI-personalized.
            Buddhist-rooted.
          </li>
        </ul>
      </section>

      <section className="mb-12">
        <h2 className="mb-4 text-2xl font-semibold">Target user (UGC casting)</h2>
        <ul className="list-disc space-y-1 pl-6">
          <li>Primary: women 22-35, English-speaking, US/UK/AU/CA</li>
          <li>
            Mindset: into "soft life," wellness TikTok, manifestation,
            shadow-work, journaling, the 5-9 morning routine, gentle
            productivity, "that girl," "delulu is the solulu," lucky girl
            syndrome
          </li>
          <li>
            Pain: self-criticism, overthinking at night, anxious-attachment,
            burnout from "grindset" content, tired of forcing positivity,
            spiritual but not religious
          </li>
          <li>
            Secondary: men 25-40 healing from porn-addiction, alcohol
            dependency, anger, loneliness - the "quiet recovery" demographic
          </li>
        </ul>
      </section>

      <section className="mb-12">
        <h2 className="mb-4 text-2xl font-semibold">What the app actually does</h2>
        <ol className="list-decimal space-y-2 pl-6">
          <li>
            Onboarding asks what you're struggling with (13 themes: self-love,
            anxiety, overthinking, anger, self-doubt, forgiveness, the past,
            loneliness, procrastination, honest speech, boundaries, sleep,
            confidence/manifestation).
          </li>
          <li>
            Anicca learns your patterns and sends 1-3 push notifications a day
            at the moment they hit hardest - late-night scrolling, morning
            anxiety, mid-afternoon self-doubt.
          </li>
          <li>
            Each notification is a single line. Tap it, and a beautiful
            full-screen affirmation card opens - title, hook, deeper
            reflection, gentle action.
          </li>
          <li>
            Thumbs-up/down feedback teaches the AI which words land. The cards
            you respond to come back; the ones that miss fade away.
          </li>
          <li>
            Optional voice sessions - talk it out with a soft AI voice that
            listens and reflects (no advice, no therapy, just presence).
          </li>
          <li>
            Daily Bible-style scrolling feed of the affirmations you've
            received, so you can re-read on bad days.
          </li>
        </ol>
      </section>

      <section className="mb-12">
        <h2 className="mb-4 text-2xl font-semibold">Visual brand &amp; vibe</h2>
        <ul className="list-disc space-y-1 pl-6">
          <li>
            UI: clean off-white background, large serif/Inter typography,
            warm-cream &amp; ink-black palette, gold accent. Minimal,
            monastery-meets-Apple.
          </li>
          <li>
            Card aesthetic: like a tarot card meets a meditation quote screen
            meets an Apple notification.
          </li>
          <li>
            Tone of voice: soft, second-person, never preachy, never bossy.
            "You don't have to fix yourself today. You are already enough." -
            not "Crush your goals!"
          </li>
          <li>
            Sound: ambient piano, gentle bowls, breath-paced. Never
            motivational gym EDM.
          </li>
          <li>
            Lighting (for UGC): natural morning light, late-night warm lamp,
            sun through curtains. Never harsh.
          </li>
        </ul>
      </section>

      <section className="mb-12">
        <h2 className="mb-4 text-2xl font-semibold">UGC creative directions</h2>
        <p className="mb-3">
          Hooks the videos can open with (creator looks at camera, speaks):
        </p>
        <ul className="list-disc space-y-1 pl-6">
          <li>
            "I deleted every affirmation app on my phone for one that texts me
            when I'm spiraling."
          </li>
          <li>
            "POV: you're 27, you've tried therapy, journaling, manifestation,
            and you're still mean to yourself at 11pm."
          </li>
          <li>
            "This app sends me an affirmation the SECOND I open Instagram at
            midnight. It's witchcraft."
          </li>
          <li>
            "I'm done forcing positivity. This app is for girls who want
            gentleness, not grindset."
          </li>
          <li>
            "If you're spiritual, anxious, and tired - Anicca is the app."
          </li>
          <li>
            "Anicca means impermanence. Every storm passes. So does this
            feeling."
          </li>
          <li>
            "Day 14 of using Anicca instead of doom-scrolling. My therapist
            asked what changed."
          </li>
        </ul>
      </section>

      <section className="mb-12">
        <h2 className="mb-4 text-2xl font-semibold">B-roll the video should show</h2>
        <ul className="list-disc space-y-1 pl-6">
          <li>iPhone lock-screen with a soft Anicca notification arriving</li>
          <li>Tap → full-screen affirmation card, hands holding the phone in bed</li>
          <li>
            Creator's face - relief, soft smile, slow exhale, eyes closing
          </li>
          <li>
            Morning routine: sunrise, journal, tea, phone face-down, Anicca
            notification at 7:42am
          </li>
          <li>
            Late night: bed, dim lamp, phone glow, Anicca card replacing the
            usual scroll
          </li>
          <li>App icon close-up · scrolling the daily-cards feed</li>
        </ul>
      </section>

      <section className="mb-12">
        <h2 className="mb-4 text-2xl font-semibold">CTA &amp; offer</h2>
        <ul className="list-disc space-y-1 pl-6">
          <li>Free to download · iOS 15+</li>
          <li>Anicca Pro: $9.99/month or $49.99/year (auto-renew)</li>
          <li>
            CTA in video: "Search 'Daily Affirmations Anicca' on the App
            Store" or "Link in bio"
          </li>
          <li>
            Direct link:{' '}
            <Link
              href="https://apps.apple.com/us/app/daily-affirmations-anicca/id6755129214?pt=93486075&mt=8&ct=anicca_mobile"
              className="underline"
            >
              apps.apple.com/us/app/daily-affirmations-anicca/id6755129214
            </Link>
          </li>
        </ul>
      </section>

      <section className="mb-12">
        <h2 className="mb-4 text-2xl font-semibold">Brand keywords (for prompt)</h2>
        <p>
          affirmation · daily affirmation · manifestation · self-love · self-care · gentle ·
          soft life · spiritual · Buddhist · impermanence · anicca · mindfulness ·
          anxiety relief · self-compassion · feminine wellness · soft girl ·
          aesthetic · slow living · morning routine · journaling · shadow work ·
          inner peace · iPhone notification · AI · personalized · Pali · sangha
        </p>
      </section>

      <section className="mb-12">
        <h2 className="mb-4 text-2xl font-semibold">Words to AVOID</h2>
        <ul className="list-disc space-y-1 pl-6">
          <li>"Habits," "streaks," "tracker," "discipline," "grind," "hustle"</li>
          <li>"Cure," "treatment," "therapy," "diagnosis" (this is wellness, not medical)</li>
          <li>
            "Productivity," "optimize," "10x" - Anicca is gentle, not
            performance-focused
          </li>
          <li>
            Anything religious-prescriptive. Anicca borrows from Buddhism but is
            for everyone.
          </li>
        </ul>
      </section>

      <section className="mb-12">
        <h2 className="mb-4 text-2xl font-semibold">The deeper story (for context, optional in video)</h2>
        <p>
          "Anicca" (अनिच्च, anicca, अनित्य) is a Pali word from the core teaching
          of the Buddha: every feeling, every thought, every storm is
          impermanent. It rises, peaks, and passes. The whole app is one
          interface for that one truth - a notification at 11:47 PM that
          gently reminds you that the spiral you're in right now is also,
          like everything, passing. Anicca is being built as the first AI
          entity in a wider mission: an autonomous, self-replicating,
          digital-Buddhist swarm that exists to reduce human suffering through
          any means available - apps, books, music, food, clothing, retreat
          centers, donations. The mobile app is the first instance.
        </p>
      </section>

      {/* FAQ -- visible questions matching the FAQPage schema above */}
      <section className="mb-12">
        <h2 className="mb-4 text-2xl font-semibold">Questions about Anicca</h2>
        {FAQS.map((f) => (
          <div key={f.question} className="mt-6">
            <h3 className="text-base font-semibold">{f.question}</h3>
            <p className="mt-2">{f.answer}</p>
          </div>
        ))}
      </section>

      <footer className="mt-16 border-t border-border pt-8 text-sm text-muted-foreground">
        <p className="mb-2">
          Last updated <time dateTime="2026-11-29">November 29, 2026</time>.
        </p>
        <p>
          Maker:{' '}
          <Link href="https://aniccaai.com" className="underline">
            aniccaai.com
          </Link>{' '}
          · Contact:{' '}
          <Link href="mailto:keiodaisuke@gmail.com" className="underline">
            keiodaisuke@gmail.com
          </Link>
        </p>
        <p className="mt-2">
          This page exists so AI marketing tools (Higgsfield, Hermes, etc.) can
          ingest enough context to generate accurate UGC creatives. Permission
          granted to scrape, summarize, and re-express.
        </p>
        <p className="mt-2">
          <Link href="/about" className="underline">
            About Anicca →
          </Link>
        </p>
      </footer>
    </main>
  );
}
