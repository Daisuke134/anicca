import type { Metadata } from "next";
import Link from "next/link";
import ResearchPostPage, {
  generateMetadata as blogGenerateMetadata,
} from "../blog/[slug]/page";

// PK-SEO5 (anicca-ops 2026-11-29): the how-to article lives in
// data/research/affirmation-notifications-iphone.json and is also served at
// /blog/<slug>. This route publishes it at the root URL the SEO brief asks for,
// /affirmation-notifications-iphone, and makes that the canonical URL.
// Claims are limited to what the shipping app declares: the App Store listing
// for Daily Affirmations - Anicca (v1.11.2, iOS 16.6 or later) says it delivers
// affirmations "through your Lock Screen, widgets, and notifications" and to
// "turn on notifications for gentle reminders during the day"; /anicca-mobile and
// /support/en state 1-3 notifications a day, one line each, tapping opens the
// full-screen card, and the permission is requested during onboarding.
// Sibling of PK-SEO1-4 (the four live iPhone how-to pages linked in the footer).
const SLUG = "affirmation-notifications-iphone";
const CANONICAL = `https://aniccaai.com/${SLUG}`;
const TITLE = "How to Set Up Affirmation Notifications on Your iPhone";
const DESCRIPTION =
  "Step-by-step guide to turning on affirmation notifications on iPhone (iOS 16.6 or later): allow notifications in Anicca, choose where the line appears, and fix the settings that stop it.";

export const dynamic = "force-static";

export async function generateMetadata(): Promise<Metadata> {
  const metadata = (await blogGenerateMetadata({
    params: { slug: SLUG },
  })) as Metadata;
  return {
    ...metadata,
    title: TITLE,
    description:
      typeof metadata.description === "string" && metadata.description
        ? metadata.description
        : DESCRIPTION,
    alternates: {
      ...(metadata.alternates ?? {}),
      canonical: CANONICAL,
      // GEO parity with the PK-SEO1-4 how-to routes (RSS type + og:image from
      // the real /feed.xml and the real 1024x1024 app icon).
      types: { "application/rss+xml": "https://aniccaai.com/feed.xml" },
    },
    openGraph: {
      title: TITLE,
      description:
        typeof metadata.description === "string" && metadata.description
          ? metadata.description
          : DESCRIPTION,
      url: CANONICAL,
      siteName: "Anicca",
      type: "website",
      images: [
        {
          url: "https://aniccaai.com/anicca-app-icon.png",
          width: 1024,
          height: 1024,
          alt: "Anicca app icon",
        },
      ],
    },
  };
}

// Visible FAQ + FAQPage for this how-to page. Every answer is built ONLY from
// facts already stated in the article itself (data/research/
// affirmation-notifications-iphone.json, served on this page): the iOS 16.6
// requirement, the onboarding permission prompt, one to three notifications a
// day, the Settings route back after "Don't Allow", the settings table, the
// troubleshooting list, and the free download / optional Premium line.
// The visible FAQ and the FAQPage JSON-LD are generated from this one array,
// so they always match verbatim.
const FAQ_ITEMS: { question: string; answer: string }[] = [
  {
    question: "How do I turn on affirmation notifications on my iPhone?",
    answer:
      "Install Anicca, a free download for iPhone on iOS 16.6 or later, and answer the onboarding questions to the end. The notification permission prompt is part of onboarding; tap \"Allow\". If the prompt has already been dismissed, open Settings, tap Notifications, tap Anicca, and turn on Allow Notifications. On that same screen you choose whether the line shows on the Lock Screen, as a banner, or only in Notification Center, plus sounds and badges.",
  },
  {
    question: "How many affirmation notifications does Anicca send each day?",
    answer:
      "One to three a day, each a single short affirmation. You turn notifications on once and the app decides when in the day each one goes out, aiming at the moments a line is most likely to reach you. There is no schedule to keep and no streak that breaks if you ignore one.",
  },
  {
    question: "I tapped \"Don't Allow\". How do I turn notifications back on?",
    answer:
      "Open Settings, tap Notifications, tap Anicca, and turn on Allow Notifications. That screen is the only route back: iOS lets an app ask for permission only once and will not show the prompt a second time.",
  },
  {
    question: "Why is my affirmation notification not showing up?",
    answer:
      "Check, in this order: Allow Notifications is on; no Sleep, Work, or custom Focus is silencing Anicca; Scheduled Summary is not holding the line in a batch; Deliver Quietly is off if you want a banner; Show Previews is not hiding the text; the app and iOS are up to date; and the notifications are not simply stacked in an iOS group, where the newest line sits at the top of the stack.",
  },
  {
    question: "Will the affirmation text show on my Lock Screen?",
    answer:
      "It depends on Show Previews in Settings, Notifications, Anicca. With Show Previews set to \"When Unlocked\" the words are hidden until Face ID, Touch ID, or your passcode unlocks the phone; with it set to \"Never\" they stay hidden. The notification itself still arrives either way.",
  },
  {
    question: "Is Anicca free?",
    answer:
      "Anicca is free to download. Anicca Premium is optional, and the current price is shown on the purchase screen before you buy. Notifications, cards, widgets, and saved favourites are all in the app.",
  },
];

const FAQ_JSON_LD = {
  "@context": "https://schema.org",
  "@type": "FAQPage",
  mainEntity: FAQ_ITEMS.map((item) => ({
    "@type": "Question",
    name: item.question,
    acceptedAnswer: { "@type": "Answer", text: item.answer },
  })),
};

export default async function AffirmationNotificationsHowToPage() {
  const content = await ResearchPostPage({ params: { slug: SLUG } });
  return (
    <>
      {content}
      <script
        type="application/ld+json"
        dangerouslySetInnerHTML={{ __html: JSON.stringify(FAQ_JSON_LD) }}
      />
      <p style={{ maxWidth: "42rem", margin: "0 auto", padding: "0 1rem", textAlign: "center" }}>
        Published <time dateTime="2026-11-29">November 29, 2026</time>.
      </p>
      <section
        style={{ maxWidth: "42rem", margin: "0 auto", padding: "2rem 1rem" }}
      >
        <h2>Frequently asked questions</h2>
        {FAQ_ITEMS.map((item) => (
          <div key={item.question}>
            <h3>{item.question}</h3>
            <p>{item.answer}</p>
          </div>
        ))}
      </section>
      <footer style={{ padding: "2rem 1rem", textAlign: "center" }}>
        <Link href="/lock-screen-affirmation-widget-iphone">
          How to put an affirmation on your iPhone Lock Screen →
        </Link>
        <br />
        <Link href="/home-screen-affirmation-widget-iphone">
          How to add an affirmation widget to your iPhone Home Screen →
        </Link>
        <br />
        <Link href="/standby-affirmations-iphone">
          How to show affirmations in iPhone StandBy mode →
        </Link>
        <br />
        <Link href="/lock-screen-affirmations-iphone">
          Lock screen affirmations: the complete guide →
        </Link>
        <br />
        <Link href="/affirmation-wallpaper-iphone">
          How to set an affirmation as your iPhone wallpaper →
        </Link>
        <br />
        <Link href="/affirmation-practice-iphone">
          How to practice affirmations on your iPhone →
        </Link>
        <br />
        <Link href="/about">About Anicca →</Link>
      </footer>
    </>
  );
}
