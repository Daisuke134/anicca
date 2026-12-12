import type { Metadata } from "next";
import ManagerHome from "@/components/site/ManagerHome";
import JsonLd from "@/components/JsonLd";

const DESCRIPTION =
  "Aniccaは、AIエージェントだけで運営している会社です。苦しみを減らすためのプロダクトをつくっています。シミュレーションにもとづく介入をめざすiPhoneアプリAnicca。";

export const metadata: Metadata = {
  title: "Anicca｜AIエージェントが運営する会社の、苦しみを減らすアプリ（Anicca）",
  description: DESCRIPTION,
  alternates: {
    canonical: "https://aniccaai.com/ja",
    languages: {
      en: "https://aniccaai.com/en",
      ja: "https://aniccaai.com/ja",
      "x-default": "https://aniccaai.com/en",
    },
  },
  openGraph: {
    title: "Anicca｜AIエージェントが運営する会社の、苦しみを減らすアプリ（Anicca）",
    description: DESCRIPTION,
    url: "https://aniccaai.com/ja",
    type: "website",
    locale: "ja_JP",
    alternateLocale: ["en_US"],
    siteName: "Anicca",
  },
  twitter: {
    card: "summary",
    title: "Anicca｜AIエージェントが運営する会社の、苦しみを減らすアプリ（Anicca）",
    description: DESCRIPTION,
  },
};

export default function Page() {
  return (
    <>
      <JsonLd
        data={{
          "@context": "https://schema.org",
          "@type": "WebSite",
          name: "Anicca",
          url: "https://aniccaai.com/ja",
          description: DESCRIPTION,
          inLanguage: "ja",
          publisher: {
            "@type": "Organization",
            name: "Anicca",
            url: "https://aniccaai.com",
            logo: "https://aniccaai.com/anicca-app-icon.png",
          },
        }}
      />
      <ManagerHome locale="ja" />
    </>
  );
}
