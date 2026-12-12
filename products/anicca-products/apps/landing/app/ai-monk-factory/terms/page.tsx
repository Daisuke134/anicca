import type { Metadata } from 'next';
import '../factory.css';

// GEO parity (audit 2026-11-23: this page's live HTML had no
// rel="canonical" and no About link; page audit 69/100
// with G-CANONICAL fail 0/3). The canonical is this page's own
// real URL; the RSS type and og:image mirror app/layout.tsx
// (the real /feed.xml and the real app icon, 1024x1024, already
// the Organization logo in public/ai/summary.json). Title is
// unchanged; description is app/layout.tsx SITE_DESCRIPTION
// verbatim, the description already served via the layout, so
// nothing about the terms text or its facts changes. The
// page's deliberate robots noindex is kept verbatim.
export const metadata: Metadata = {
  title: 'AI Monk Factory — Terms',
  description: 'Anicca is a company run entirely by AI agents. Its products quietly take suffering off your plate: Life Manager for your time, and Anicca, an iPhone app aiming at simulation-based intervention.',
  robots: { index: false, follow: true },
  alternates: {
    canonical: 'https://aniccaai.com/ai-monk-factory/terms',
    types: { 'application/rss+xml': 'https://aniccaai.com/feed.xml' },
  },
  openGraph: {
    title: 'AI Monk Factory — Terms',
    description: 'Anicca is a company run entirely by AI agents. Its products quietly take suffering off your plate: Life Manager for your time, and Anicca, an iPhone app aiming at simulation-based intervention.',
    url: 'https://aniccaai.com/ai-monk-factory/terms',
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
export default function FactoryTerms() {
  return <main className="mf-shell"><article className="mf-legal"><a href="/ai-monk-factory">← Monk Factory</a><h1>Factory terms</h1>
    <p>AI Monk Factory is operated by Daisuke Narita, an individual business owner. Contact: <a href="mailto:keiodaisuke@gmail.com">keiodaisuke@gmail.com</a>. These product terms apply alongside our <a href="/terms/en">general terms</a>.</p>
    <h2>Who can use the studio</h2><p>This studio is for creators aged 18 or older. You must be at least 18 to use it and must not provide access to people under 18.</p>
    <h2>Your subscription</h2><p>Get 3 completed videos free, each no longer than 20 seconds, with no card and no time limit. No time-based trial is offered. Failed generations use one of up to 6 safety attempts but do not consume a completed free video. If the safety limit is reached before 3 videos are complete, no subscription charge starts; contact support to finish the free offer. After all 3 videos are complete, the plan is $199 USD per month, billed automatically through Stripe only after you choose to subscribe. Checkout shows the charge and renewal details before you subscribe. Taxes, if applicable, are shown at checkout.</p>
    <p>Each paid billing period includes up to 30 completed videos, each no longer than 45 seconds, with a maximum of 36 generation attempts. One original avatar is included and reused. Unused allowance does not roll over. A provider request with an unknown outcome remains reserved while its status is checked and is never automatically resent.</p>
    <h2>Automatic posting, stopping, and cancellation</h2><p>Before Instagram OAuth, the studio explains that a successful connection starts automatic daily avatar/video creation and publishing to that account. By connecting, you authorize that daily workflow until you stop it. The free allowance stops after its limit. Use Stop in the studio at any time to stop new automatic generation and publishing; this does not cancel a paid subscription. Use “Manage or cancel subscription” in the studio to cancel through Stripe. A cancellation or paused billing stops new paid generation and daily publishing; work already submitted to an external provider may finish. Existing published posts are not automatically removed.</p>
    <p>Contact support about billing mistakes, failed service delivery, or refund requests. These terms do not limit rights that apply under consumer law.</p>
    <h2>Instagram and your content</h2><p>Connect only an Instagram Business or Creator account you are authorized to manage. Connecting Instagram is your instruction to start daily generation and publishing while your free allowance or paid subscription is active. You can stop daily posting at any time. Generation and publishing depend on provider availability, account permissions, and your remaining allowance.</p>
    <p>The generated monk is a fictional AI character. Do not present it as a real person, copy another creator’s identity, or remove AI disclosures to mislead viewers. You remain responsible for the accounts and content you authorize us to publish.</p>
    <h2>What is and is not promised</h2><p>We provide creation and publishing tools. We do not guarantee followers, views, sales, earnings, or uninterrupted access to third-party platforms. The research database records sources and uncertainty; public claims about other creators are not audited financial results. Generated content is not professional medical, legal, or financial advice.</p>
    <h2>Your information</h2><p>See the <a href="/ai-monk-factory/privacy">Factory privacy notice</a> for the information used to create videos, manage subscriptions, and connect Instagram. Contact support to request access, correction, or deletion.</p>
  <p><a href="/about">About Anicca →</a></p>
  </article></main>;
}
