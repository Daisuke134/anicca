import type { Metadata } from 'next';

// GEO parity (audit 2026-11-22: this terms page scored 78/100 with
// meta has_canonical=false / canonical_url empty, brand_entity
// has_about_link=false and google_ai G-CANONICAL fail 0/3). The
// canonical is this page's own real URL; the RSS type and og:image
// mirror app/layout.tsx (the real /feed.xml and the real app icon,
// 1024x1024, already the Organization logo in public/ai/summary.json).
// Title is unchanged; the description is app/layout.tsx's
// SITE_DESCRIPTION verbatim, which is the description this page
// already serves via the layout, so nothing about the terms
// text or its facts changes.
const TERMS_DESCRIPTION =
  'Anicca is a company run entirely by AI agents. Its products quietly take suffering off your plate: Life Manager for your time, and Anicca, an iPhone app aiming at simulation-based intervention.';

export const metadata: Metadata = {
  title: 'Terms of Use | Anicca',
  description: TERMS_DESCRIPTION,
  alternates: {
    canonical: 'https://aniccaai.com/terms',
    types: { 'application/rss+xml': 'https://aniccaai.com/feed.xml' },
  },
  openGraph: {
    title: 'Terms of Use | Anicca',
    description: TERMS_DESCRIPTION,
    url: 'https://aniccaai.com/terms',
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

// GEO (2026-11-30): G-DATES parity — the audit warned "Date only in
// structured data" (page audit 81/100, google_ai 17/20). This page
// already shows its real revision date ("Last Updated: October 25,
// 2026") as plain text; the WebPage node below carries that same
// real date (2026-10-25, the terms' own stated revision date —
// not bumped, because the terms text did not change today), and
// the visible line now carries it in a <time dateTime> element so
// crawlers can read it and it matches the structured data.
const TERMS_PAGE_LD = {
  '@context': 'https://schema.org',
  '@type': 'WebPage',
  name: 'Terms of Use | Anicca',
  url: 'https://aniccaai.com/terms/en',
  dateModified: '2026-10-25',
};

export default function TermsEN() {
  return (
    <main className="container mx-auto max-w-3xl px-4 py-24">
      <script type="application/ld+json" dangerouslySetInnerHTML={{ __html: JSON.stringify(TERMS_PAGE_LD) }} />
      <h1 className="text-3xl font-bold text-foreground">Terms of Use</h1>
      <p className="mt-6 text-muted-foreground">
        These Terms of Use apply to the Anicca iOS app (the &quot;Service&quot;). By using the Service, you agree to these Terms.
      </p>

      <h2 className="mt-10 text-xl font-semibold text-foreground">1. Business Information</h2>
      <p className="mt-3 text-muted-foreground">Daisuke Narita (Individual Business Owner) / keiodaisuke@gmail.com</p>

      <h2 className="mt-10 text-xl font-semibold text-foreground">2. Service Overview</h2>
      <p className="mt-3 text-muted-foreground">
        Anicca provides notifications and in-app content to support behavior change. The Service is not a medical device and does not provide medical,
        psychological, legal, or other professional advice.
      </p>

      <h2 className="mt-10 text-xl font-semibold text-foreground">3. Accounts</h2>
      <p className="mt-3 text-muted-foreground">
        You may use the Service without signing in. If you choose to sign in with Apple, you are responsible for maintaining the security of your device and
        account.
      </p>

      <h2 className="mt-10 text-xl font-semibold text-foreground">4. Subscriptions and Billing (iOS)</h2>
      <p className="mt-3 text-muted-foreground">
        Subscriptions (if offered) are billed through your Apple ID via the App Store. Cancellation and refunds are handled by Apple, and the Apple Standard
        EULA applies.
      </p>
      <p className="mt-3 text-muted-foreground">
        Reference:{' '}
        <a className="text-primary underline" href="https://www.apple.com/legal/internet-services/itunes/dev/stdeula/" target="_blank" rel="noreferrer">
          Apple Standard EULA
        </a>
      </p>

      <h2 className="mt-10 text-xl font-semibold text-foreground">5. Prohibited Conduct</h2>
      <ul className="mt-3 list-disc pl-6 text-foreground space-y-2">
        <li>Violating laws or public order and morals</li>
        <li>Interfering with the operation of the Service or attempting unauthorized access</li>
        <li>Reverse engineering or abusing the Service</li>
        <li>Infringing intellectual property or privacy rights of others</li>
      </ul>

      <h2 className="mt-10 text-xl font-semibold text-foreground">6. Intellectual Property</h2>
      <p className="mt-3 text-muted-foreground">
        All intellectual property rights related to the Service belong to the operator or rightful licensors. You may not reproduce or modify content without
        permission.
      </p>

      <h2 className="mt-10 text-xl font-semibold text-foreground">7. Disclaimer and Limitation of Liability</h2>
      <p className="mt-3 text-muted-foreground">
        The Service is provided on an &quot;as is&quot; basis. To the maximum extent permitted by law, the operator is not liable for indirect or consequential
        damages.
      </p>

      <h2 className="mt-10 text-xl font-semibold text-foreground">8. Changes to the Service / Terms</h2>
      <p className="mt-3 text-muted-foreground">
        We may update the Service or these Terms as needed. Material changes will be posted on this page and/or announced in the app.
      </p>

      <h2 className="mt-10 text-xl font-semibold text-foreground">9. Governing Law and Jurisdiction</h2>
      <p className="mt-3 text-muted-foreground">
        These Terms are governed by the laws of Japan. Any dispute shall be subject to the exclusive jurisdiction of the Tokyo District Court or Tokyo Summary
        Court.
      </p>

      <h2 className="mt-10 text-xl font-semibold text-foreground">9a. Social Publishing (TikTok and YouTube)</h2>
      <p className="mt-3 text-muted-foreground">Anicca also operates a publishing tool (the &quot;Anicca&quot; app registered with TikTok for Developers and Google/YouTube) that we use to publish our own Anicca content to our own TikTok and YouTube accounts and to view the performance of that content. By connecting an account, you authorize the tool to post videos you or we prepared and to read basic profile information, video lists, and view statistics for that account. Use of these platforms is also subject to the TikTok Terms of Service and the YouTube Terms of Service. You can revoke access at any time from your TikTok or Google account settings.</p>

      <h2 className="mt-10 text-xl font-semibold text-foreground">10. Contact</h2>
      <p className="mt-3 text-muted-foreground">Please contact keiodaisuke@gmail.com.</p>

      <p className="mt-10 text-muted-foreground">
        <a href="/about" className="underline">About Anicca →</a>
      </p>

      <p className="mt-12 text-right text-sm text-muted-foreground">Last Updated: <time dateTime="2026-10-25">October 25, 2026</time></p>
    </main>
  );
}

