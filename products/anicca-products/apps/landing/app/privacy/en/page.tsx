import type { Metadata } from 'next';

// GEO parity (audit 2026-11-22: this privacy page scored 79/100 with
// meta has_canonical=false / canonical_url empty, brand_entity
// has_about_link=false and google_ai G-CANONICAL fail 0/3). The
// canonical is this page's own real URL; the RSS type and og:image
// mirror app/layout.tsx (the real /feed.xml and the real app icon,
// 1024x1024, already the Organization logo in public/ai/summary.json).
// Title is unchanged; the description is app/layout.tsx's
// SITE_DESCRIPTION verbatim, which is the description this page
// already serves via the layout, so nothing about the policy
// text or its facts changes.
const PRIVACY_DESCRIPTION =
  'Anicca is a company run entirely by AI agents. Its products quietly take suffering off your plate: Life Manager for your time, and Anicca, an iPhone app aiming at simulation-based intervention.';

export const metadata: Metadata = {
  title: 'Privacy Policy | Anicca',
  description: PRIVACY_DESCRIPTION,
  alternates: {
    canonical: 'https://aniccaai.com/privacy',
    types: { 'application/rss+xml': 'https://aniccaai.com/feed.xml' },
  },
  openGraph: {
    title: 'Privacy Policy | Anicca',
    description: PRIVACY_DESCRIPTION,
    url: 'https://aniccaai.com/privacy',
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
// structured data" (page audit 83/100, google_ai 17/20). This page
// already shows its real revision date ("Last Updated: October 25,
// 2026") as plain text; the WebPage node below carries that same
// real date (2026-10-25, the policy's own stated revision date —
// not bumped, because the policy text did not change today), and
// the visible line now carries it in a <time dateTime> element so
// crawlers can read it and it matches the structured data.
const PRIVACY_PAGE_LD = {
  '@context': 'https://schema.org',
  '@type': 'WebPage',
  name: 'Privacy Policy | Anicca',
  url: 'https://aniccaai.com/privacy/en',
  dateModified: '2026-10-25',
};

export default function PrivacyEN() {
  return (
    <main className="container mx-auto max-w-3xl px-4 py-24">
      <script type="application/ld+json" dangerouslySetInnerHTML={{ __html: JSON.stringify(PRIVACY_PAGE_LD) }} />
      <h1 className="text-3xl font-bold text-foreground">Privacy Policy</h1>
      <p className="mt-6 text-muted-foreground">
        This policy describes how we handle user data, including personal information, in the Anicca iOS app (the &quot;Service&quot;).
      </p>

      <h2 className="mt-10 text-xl font-semibold text-foreground">1. Business Information</h2>
      <p className="mt-3 text-muted-foreground">Daisuke Narita (Individual Business Owner) / keiodaisuke@gmail.com</p>

      <h2 className="mt-10 text-xl font-semibold text-foreground">2. Scope of Application</h2>
      <p className="mt-3 text-muted-foreground">
        This policy applies to the Service and related support communications. It also applies to our website pages that link to this policy.
      </p>

      <h2 className="mt-10 text-xl font-semibold text-foreground">3. Information We Collect</h2>
      <ul className="mt-3 list-disc pl-6 text-foreground space-y-2">
        <li>Device identifiers (e.g., identifierForVendor / device-id) used for basic functionality and fraud/abuse prevention</li>
        <li>Optional account information from Sign in with Apple (Apple user identifier; email/name only if provided)</li>
        <li>In-app settings and preferences (e.g., selected problems, language preference)</li>
        <li>App usage/analytics events (e.g., onboarding progress, paywall events, notification interactions)</li>
        <li>Subscription status information (managed via App Store / RevenueCat)</li>
        <li>Support communications (e.g., emails you send to our support address)</li>
      </ul>

      <h3 className="mt-6 text-lg font-semibold text-foreground">Practice sync and model training</h3>
      <p className="mt-3 text-muted-foreground">Practice records on our server: the app stores your existing practice history and each new record of meditation, the five precepts (including your answer for each precept), good deeds, awareness, and nightly reviews in our Railway PostgreSQL database. Each event is linked to your Anicca account or guest ID and includes the time, duration, locale, app version, and build. This sync does not send chats or free-text entries. Offline records remain queued on your device and are sent when a connection returns. We use synced records for model training only if you separately turn on 'Allow use for model training', which is off by default, and only records uploaded while that consent is on. Turning training off excludes your records from future training. Turning off 'Save practice records to server' in the app menu, or deleting your account, deletes these practice records from the server; if you are offline, the deletion is sent when the connection returns.</p>

      <h2 className="mt-10 text-xl font-semibold text-foreground">4. Main Collection Methods</h2>
      <ul className="mt-3 list-disc pl-6 text-foreground space-y-2">
        <li>Information you enter in the app</li>
        <li>Information generated by your interactions with the app (events/logs)</li>
        <li>Information received from the App Store and our subscription infrastructure (RevenueCat)</li>
        <li>Support inquiries sent to our support desk</li>
      </ul>

      <h2 className="mt-10 text-xl font-semibold text-foreground">5. Purpose of Use</h2>
      <ul className="mt-3 list-disc pl-6 text-foreground space-y-2">
        <li>Provide and improve the Service</li>
        <li>Deliver notifications you opt into and measure engagement to improve them</li>
        <li>Manage subscriptions and entitlement status</li>
        <li>Analytics, debugging, and security measures</li>
        <li>Respond to support inquiries and send important notices</li>
      </ul>

      <h2 className="mt-10 text-xl font-semibold text-foreground">6. Third-Party Provision and Outsourcing</h2>
      <p className="mt-3 text-muted-foreground">
        We use the following vendors to operate the Service. Information may be transmitted to them as necessary for service provision.
      </p>
      <ul className="mt-3 list-disc pl-6 text-foreground space-y-2">
        <li>Apple (App Store billing, Sign in with Apple, SKAdNetwork attribution, and related platform services)</li>
        <li>RevenueCat (subscription/entitlement management)</li>
        <li>Superwall (paywall presentation and related analytics)</li>
        <li>Mixpanel (product analytics)</li>
        <li>Singular (mobile measurement/attribution)</li>
        <li>Railway / hosting providers (API hosting and operational logs)</li>
      </ul>

      <h2 className="mt-10 text-xl font-semibold text-foreground">8. Data We Do Not Collect</h2>
      <p className="mt-3 text-muted-foreground">
        The Service does not access HealthKit data, motion/activity data, or Screen Time data.
      </p>

      <h2 className="mt-10 text-xl font-semibold text-foreground">9. Retention Period and Deletion</h2>
      <ul className="mt-3 list-disc pl-6 text-foreground space-y-2">
        <li>Identifiers on device: Reset when the app is deleted (IDFV behavior)</li>
        <li>Authentication tokens (if any): Stored on device and deleted upon logout or invalidation</li>
        <li>Support history: Stored for a reasonable period to respond and maintain records</li>
      </ul>

      <h2 className="mt-10 text-xl font-semibold text-foreground">10. Security Measures</h2>
      <ul className="mt-3 list-disc pl-6 text-foreground space-y-2">
        <li>Secure communication (HTTPS/TLS)</li>
        <li>Appropriate access controls and operational monitoring</li>
      </ul>

      <h2 className="mt-10 text-xl font-semibold text-foreground">11. User Rights</h2>
      <p className="mt-3 text-muted-foreground">
        Users can request disclosure, correction, suspension of use, or deletion of their information. Please contact keiodaisuke@gmail.com.
      </p>

      <h3 className="mt-6 text-lg font-semibold text-foreground">Account Deletion (iOS)</h3>
      <p className="mt-3 text-muted-foreground">
        If the app provides an account deletion function, you can complete it within the app from the account section.
      </p>

      <h2 className="mt-10 text-xl font-semibold text-foreground">12. Cookies</h2>
      <p className="mt-3 text-muted-foreground">
        The landing page does not set analytics cookies. We use a first-party, cookieless pageview/event counter on aniccaai.com that stores only aggregate path and funnel counts (no IP addresses, no device identifiers, no personal profiles).
      </p>

      <h2 className="mt-10 text-xl font-semibold text-foreground">13. Use by Minors</h2>
      <p className="mt-3 text-muted-foreground">Users under 13 years of age cannot use this service without parental consent.</p>

      <h2 className="mt-10 text-xl font-semibold text-foreground">14. Compliance</h2>
      <p className="mt-3 text-muted-foreground">We comply with the Personal Information Protection Act and other related laws and guidelines.</p>

      <h2 className="mt-10 text-xl font-semibold text-foreground">15. Revisions</h2>
      <p className="mt-3 text-muted-foreground">When revisions are made, we will announce them on this page, and important changes will be notified through in-app notifications, etc.</p>

      <h2 className="mt-10 text-xl font-semibold text-foreground">15a. TikTok and YouTube Publishing</h2>
      <p className="mt-3 text-muted-foreground">Our publishing tool (the &quot;Anicca&quot; app on TikTok for Developers and Google/YouTube) connects only to accounts that we own or that explicitly authorize it. When connected, it may access: TikTok basic profile information (open ID, display name, avatar), TikTok profile and video statistics (follower, like, and view counts), and the TikTok video list; and on YouTube, channel information, the list of uploaded videos, and their view statistics. We use this data only to publish our own content and to show performance statistics to ourselves. We do not sell this data, do not share it with third parties for advertising, and do not use it for any other purpose. Access tokens are stored securely and deleted when access is revoked. You can revoke access at any time in your TikTok or Google account settings, or request deletion by contacting keiodaisuke@gmail.com. Our use of YouTube data complies with the Google API Services User Data Policy.</p>

      <h2 className="mt-10 text-xl font-semibold text-foreground">16. Contact</h2>
      <p className="mt-3 text-muted-foreground">Please contact keiodaisuke@gmail.com.</p>

      <p className="mt-10 text-muted-foreground">
        <a href="/about" className="underline">About Anicca →</a>
      </p>

      <p className="mt-12 text-right text-sm text-muted-foreground">Last Updated: <time dateTime="2026-10-25">October 25, 2026</time></p>
    </main>
  );
}










