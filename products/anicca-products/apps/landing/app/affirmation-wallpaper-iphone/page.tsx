import type { Metadata } from "next";
import Link from "next/link";
import ResearchPostPage, {
  generateMetadata as blogGenerateMetadata,
} from "../blog/[slug]/page";

// PK-SEO6 (anicca-ops 2026-11-29): the how-to article lives in
// data/research/affirmation-wallpaper-iphone.json and is also served at
// /blog/<slug>. This route publishes it at the root URL the SEO brief asks for,
// /affirmation-wallpaper-iphone, and makes that the canonical URL.
// Claims are limited to what the page itself states: the iPhone wallpaper picker
// does not add text, the clock and date sit in roughly the top 30% of the Lock
// Screen, and the free browser wallpaper maker exports a 1179×2556 PNG without
// sending what you type. Sibling of PK-SEO1-5 (the five live iPhone how-to
// pages linked in the footer).
const SLUG = "affirmation-wallpaper-iphone";
const CANONICAL = `https://aniccaai.com/${SLUG}`;
const TITLE = "How to Set an Affirmation Wallpaper on Your iPhone";
const DESCRIPTION =
  "Step-by-step guide to making an affirmation wallpaper for iPhone and setting it on the Lock Screen (iOS 16 or later), plus the Anicca widget that changes the line without a new image.";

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
      // GEO parity with the PK-SEO1-5 how-to routes (RSS type + og:image from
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
// affirmation-wallpaper-iphone.json, served on this page): the wallpaper
// picker does not add text, a wallpaper does not change on its own, the clock
// occupies roughly the top 30%, the wallpaper pair / separate Home Screen
// choice, the free browser wallpaper maker (1179×2556 PNG, no signup, input
// not sent, Japanese interface), and the free download / optional Premium line.
// The visible FAQ and the FAQPage JSON-LD are generated from this one array,
// so they always match verbatim.
const FAQ_ITEMS: { question: string; answer: string }[] = [
  {
    question: "Can I type an affirmation directly on my iPhone wallpaper?",
    answer:
      "No. The iPhone wallpaper picker chooses an image; it does not add text. Make the image first in a design app such as Keynote, Pages, Freeform, or Canva, or with Anicca's free wallpaper maker, save it to Photos, then set it in Settings, Wallpaper, Add New Wallpaper.",
  },
  {
    question: "Will the affirmation change on its own?",
    answer:
      "No. A wallpaper is a still image, so it shows the same line until you replace it. If you want the line to change, use the Anicca widget on the Lock Screen or Home Screen, or turn on affirmation notifications.",
  },
  {
    question: "Where should I put the text so the clock does not cover it?",
    answer:
      "Keep the line in the middle or lower middle of the image. The clock and date occupy roughly the top 30% of the Lock Screen, so text placed there will sit under them.",
  },
  {
    question: "Can I use the same image on the Lock Screen and the Home Screen?",
    answer:
      "Yes. Set it as a wallpaper pair, or set the Lock Screen and Home Screen separately. The Home Screen has icons on top, so a quieter version of the image often works better there.",
  },
  {
    question: "Is the Anicca wallpaper maker free?",
    answer:
      "Yes. It runs in the browser, needs no signup, and does not send what you type. It exports a 1179×2556 PNG sized for an iPhone Lock Screen, and it keeps the text out of the top area where the clock sits. The interface is in Japanese.",
  },
  {
    question: "Is Anicca free?",
    answer:
      "Anicca is free to download. Anicca Premium is optional, and the current price is shown on the purchase screen before you buy. Widgets, cards, and saved favourites are in the app.",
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

export default async function AffirmationWallpaperHowToPage() {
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
        <Link href="/affirmation-notifications-iphone">
          How to set up affirmation notifications on your iPhone →
        </Link>
        <br />
        <Link href="/affirmation-app/ja/wallpaper">
          Free affirmation wallpaper maker for iPhone →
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
