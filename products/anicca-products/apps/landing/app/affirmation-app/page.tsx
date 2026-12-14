import AffirmationLanding from '@/components/affirmation/AffirmationLanding';
import JsonLd from '@/components/JsonLd';

export const metadata = {
  title: "Anicca: Simulation-Based Intervention, Starting as a Free iPhone App",
  description:
    "Anicca aims to reach the right person at the right time by the right means, using simulation. The free iPhone app today (current App Store release) picks words from your answers and notifies you at a time Anicca decides. Simulation-driven choice is still to come.",
  alternates: {
    canonical: 'https://aniccaai.com/affirmation-app',
    languages: {
      en: 'https://aniccaai.com/affirmation-app',
      ja: 'https://aniccaai.com/affirmation-app/ja',
    },
    // RSS parity with app/layout.tsx (GEO audit 2026-11-21: this page
    // scored signals has_rss=false because this alternates override
    // drops the layout's RSS types). /feed.xml is the site's real
    // articles feed.
    types: {
      'application/rss+xml': 'https://aniccaai.com/feed.xml',
    },
  },
};

const APP_STORE_URL = 'https://apps.apple.com/app/id6755129214';

const SAME_AS = [
  APP_STORE_URL,
  'https://www.saashub.com/anicca-ai',
  'https://www.youtube.com/@anicca-ai',
  'https://dev.to/aniccaapp',
];

const jsonLd = {
  '@context': 'https://schema.org',
  '@type': 'SoftwareApplication',
  name: 'Anicca – Daily Affirmations',
  alternateName: 'Daily Affirmations - Anicca',
  applicationCategory: 'HealthApplication',
  operatingSystem: 'iOS 16.6+',
  url: 'https://aniccaai.com/affirmation-app',
  description: metadata.description,
  offers: { '@type': 'Offer', price: '0', priceCurrency: 'USD' },
  downloadUrl: `${APP_STORE_URL}?pt=93486075&ct=affirmation_app_en&mt=8`,
  sameAs: SAME_AS,
  publisher: { '@type': 'Organization', name: 'Anicca', url: 'https://aniccaai.com', sameAs: SAME_AS },
};

const webPageLd = {
  '@context': 'https://schema.org',
  '@type': 'WebPage',
  name: metadata.title,
  url: 'https://aniccaai.com/affirmation-app',
  dateModified: '2026-11-30',
};

const faqLd = {
  '@context': 'https://schema.org',
  '@type': 'FAQPage',
  mainEntity: [
    { '@type': 'Question', name: "What is Anicca?", acceptedAnswer: { '@type': 'Answer', text: "Anicca aims at simulation-based intervention: reaching the right person, at the right time, by the right means. The iPhone app today (current App Store release) picks a short line for you from your answers to a few opening questions and notifies you at a time Anicca decides. Choosing who, when and by what means with simulation is what comes next. It is a support tool, not a medical treatment." } },
    { '@type': 'Question', name: "How do I receive cards?", acceptedAnswer: { '@type': 'Answer', text: "Choose the topics you want support with, then allow notifications on your iPhone if you want the line to arrive during the day. You can manage that permission in iPhone Settings at any time. You can also add a Lock Screen widget so a new line is there when you pick up the phone. Opening the app is optional once that is set." } },
    { '@type': 'Question', name: "What does Anicca mean?", acceptedAnswer: { '@type': 'Answer', text: "Anicca is a Pāli word for impermanence: things change, including the feeling you are in right now. That idea sits behind the app's gentle tone. The cards are written to be short, specific and believable, not as a command to stay positive. The name is also the name of the company that makes the app." } },
    { '@type': 'Question', name: "How much does it cost?", acceptedAnswer: { '@type': 'Answer', text: "Anicca is free to download. Anicca Premium is $59.99/year in the US, with a 3-day free trial. Local prices, available plans, and renewal terms are shown on the purchase screen before you pay. Check that screen, not a blog post, for the price in your country." } },
    { '@type': 'Question', name: "Which iPhones are supported?", acceptedAnswer: { '@type': 'Answer', text: "Anicca requires iOS 16.6 or later, which is the compatibility listed on the App Store on 29 November 2026 (version 1.11.2). Older iPhones that cannot run that system are not supported. Check the live App Store listing for current compatibility before you download." } },
    { '@type': 'Question', name: "Where can I read about privacy?", acceptedAnswer: { '@type': 'Answer', text: "The Privacy Policy is linked from the App Store listing and from this site. Read that document for details about how your data is handled. The product is built so you can use the cards without a social feed or a public profile." } },
    { '@type': 'Question', name: "What should I do when I feel down?", acceptedAnswer: { '@type': 'Answer', text: "Do one small, kind thing instead of waiting to feel better. Anicca sends one short, specific line to your iPhone at a time Anicca picks for you, so the words reach you in the moment you struggle. It is a support tool, not a replacement for care from a clinician." } },
    { '@type': 'Question', name: "What is the best app for low self-worth?", acceptedAnswer: { '@type': 'Answer', text: "If you want the largest, most-reviewed library, I am – Daily Affirmations is the safe default (741,077 ratings at 4.83, read 30 November 2026). If your problem is that you never open wellness apps, Anicca is built differently: it notifies you with one short line instead of waiting to be opened, with no streaks or score." } },
    { '@type': 'Question', name: "How do I stop overthinking at night?", acceptedAnswer: { '@type': 'Answer', text: "Give the loop one place to land instead of rehearsing every outcome. Anicca lets you pick the concern — overthinking, self-criticism, anxiety — and delivers a short card by notification, including at night, so you have one sentence to hold rather than a spiral. Persistent low mood deserves professional help." } },
    { '@type': 'Question', name: "Is Anicca free?", acceptedAnswer: { '@type': 'Answer', text: "Anicca is free to download on the App Store. Anicca Premium is $59.99/year in the US with a 3-day free trial; local prices, other plans and renewal terms appear on the purchase screen before you pay. The free download alone already sends cards — the subscription only adds more." } },
  ],
};

export default function Page() {
  return (
    <>
      <JsonLd data={jsonLd} />
      <JsonLd data={webPageLd} />
      <JsonLd data={faqLd} />
      <AffirmationLanding locale="en" />
      <nav aria-label="Guides and FAQ" style={{ maxWidth: 960, margin: "0 auto", padding: "24px 16px 48px" }}><h2>Guides and FAQ</h2><ul><li><a href="/best-affirmation-apps">What is the best affirmation app for iPhone in 2026?</a></li><li><a href="/compare/anicca-vs-i-am/">Anicca vs I am</a></li><li><a href="/compare/anicca-vs-thinkup/">Anicca vs ThinkUp</a></li><li><a href="/blog/best-affirmation-apps-2026-11-05">Best affirmation apps for iPhone, tested and compared</a></li><li><a href="/affirmation-app-faq/">Anicca FAQ</a></li><li><a href="/guides/best-free-affirmation-app-iphone/">Best free daily affirmation app for iPhone</a></li><li><a href="/guides/affirmation-reminder-app/">How to set daily affirmation reminders on iPhone</a></li><li><a href="/ja/best-affirmation-apps">アファメーションアプリおすすめ比較（日本語）</a></li><li><a href="/about">About Anicca</a></li></ul></nav>
      <p style={{ maxWidth: 960, margin: "0 auto", padding: "0 16px 48px", fontSize: 14 }}>Last updated <time dateTime="2026-11-30">November 30, 2026</time>.</p>
    </>
  );
}
