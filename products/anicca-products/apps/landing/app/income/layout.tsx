import type { Metadata } from "next";
import type { ReactNode } from "react";

const INCOME_TITLE = "Anicca Basic Income";
const INCOME_DESCRIPTION =
  "Sign-ups for Anicca Basic Income are paused. Anicca does not earn enough to pay one today.";

export const metadata: Metadata = {
  title: INCOME_TITLE,
  description: INCOME_DESCRIPTION,
  alternates: {
    canonical: "https://aniccaai.com/income",
    types: { "application/rss+xml": "https://aniccaai.com/feed.xml" },
  },
  openGraph: {
    title: INCOME_TITLE,
    description: INCOME_DESCRIPTION,
    url: "https://aniccaai.com/income",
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

export default function IncomeLayout({ children }: { children: ReactNode }) {
  return (
    <>
      {children}
      <div style={{ textAlign: "center", padding: "0 20px 32px" }}>
        <a href="/about" style={{ fontSize: 11, letterSpacing: "0.2em", textTransform: "uppercase", color: "#6b6560" }}>
          About Anicca →
        </a>
      </div>
    </>
  );
}
