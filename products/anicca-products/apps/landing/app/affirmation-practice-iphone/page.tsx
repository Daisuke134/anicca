import type { Metadata } from "next";
import Link from "next/link";
import ResearchPostPage, {
  generateMetadata as blogGenerateMetadata,
} from "../blog/[slug]/page";

// PK-SEO7 (anicca-ops 2026-11-30): the how-to article lives in
// data/research/affirmation-practice-iphone.json and is also served at /blog/<slug>. This route
// publishes it at the root URL the SEO brief asks for, /affirmation-practice-iphone, and makes that
// the canonical URL. Topic copied from the Monkey Taps (I am) how-to machine,
// which runs a "how to practice affirmations" guide; this is the uncovered
// "affirmation practice" query, distinct from the reminder, notification,
// widget, wallpaper and StandBy pages already live (PK-SEO1-6). Claims are
// limited to what the shipping app declares: one line by notification or widget,
// the onboarding themes, thumbs-up/down learning, no streak, free download.
const SLUG = "affirmation-practice-iphone";
const CANONICAL = `https://aniccaai.com/${SLUG}`;
const TITLE = "How to Practice Affirmations on Your iPhone";
const DESCRIPTION =
  "A short daily-affirmation practice for iPhone: pick one line you will not argue with, settle your body, read it once at a moment you already keep, and put it where you look.";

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

// Visible FAQ + FAQPage generated from this one array so they always match.
// Every answer is built only from facts stated in the article itself.
const FAQ_ITEMS: { question: string; answer: string }[] = [
  {
    question: "How do I practice affirmations on my iPhone?",
    answer:
      "Pick one line you will not argue with, choose a moment you already keep every day, take one slow breath to settle your body, and read the line once on purpose. Put it where you already look, such as a daily reminder, a widget, or a wallpaper, so you do not have to remember to open an app. The practice is the reading and the pause, not collecting more lines.",
  },
  {
    question: "How many affirmations should I use in one practice?",
    answer:
      "One. A single sentence you can read at your worst without your mind filing an appeal against it is the whole practice. More lines tend to make the habit heavier, not stronger.",
  },
  {
    question: "How long should the practice take?",
    answer:
      "About two minutes. One slow breath, one read of the line, and a moment to notice what came up. Consistency at the same time each day matters more than length.",
  },
  {
    question: "Should I repeat the affirmation until it feels true?",
    answer:
      "No. Read it once. Repeating until a feeling arrives is how a small daily habit turns into a ritual you feel you owe. If it did not change anything, that is allowed; the point was the pause, not a result.",
  },
  {
    question: "Do I need an app to practice affirmations?",
    answer:
      "No. A daily reminder with one line is enough to start. Anicca is a free iPhone app that sends one short line as a notification or shows it on a widget if you would rather the line be chosen and delivered for you; it has no streak to keep and nothing to complete.",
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

export default async function AffirmationPracticeHowToPage() {
  const content = await ResearchPostPage({ params: { slug: SLUG } });
  return (
    <>
      {content}
      <script
        type="application/ld+json"
        dangerouslySetInnerHTML={{ __html: JSON.stringify(FAQ_JSON_LD) }}
      />
      <p style={{ maxWidth: "42rem", margin: "0 auto", padding: "0 1rem", textAlign: "center" }}>
        Published <time dateTime="2026-11-30">November 30, 2026</time>.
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
        <Link href="/affirmation-notifications-iphone">
          How to set up affirmation notifications on your iPhone →
        </Link>
        <br />
        <Link href="/home-screen-affirmation-widget-iphone">
          How to add an affirmation widget to your iPhone Home Screen →
        </Link>
        <br />
        <Link href="/lock-screen-affirmation-widget-iphone">
          How to put an affirmation on your iPhone Lock Screen →
        </Link>
        <br />
        <Link href="/standby-affirmations-iphone">
          How to show affirmations in iPhone StandBy mode →
        </Link>
        <br />
        <Link href="/affirmation-wallpaper-iphone">
          How to set an affirmation as your iPhone wallpaper →
        </Link>
        <br />
        <Link href="/lock-screen-affirmations-iphone">
          Lock screen affirmations: the complete guide →
        </Link>
        <br />
        <Link href="/about">About Anicca →</Link>
      </footer>
    </>
  );
}
