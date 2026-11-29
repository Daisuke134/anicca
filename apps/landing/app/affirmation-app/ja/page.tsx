import AffirmationLanding from '@/components/affirmation/AffirmationLanding';
import JsonLd from '@/components/JsonLd';

export const metadata = {
  title: "自分にやさしい言葉を。毎日のアファメーション | Anicca",
  description:
    "Aniccaは、自己否定や考えすぎ、難しい日に読む短いカードを届けるiPhoneのアファメーションアプリです。悩みを選び、通知を有効にして受け取ります。無料ダウンロード、任意のアプリ内サブスクリプション。",
  alternates: {
    canonical: 'https://aniccaai.com/affirmation-app/ja',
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

const APP_STORE_URL_JP = 'https://apps.apple.com/jp/app/id6755129214';

const jsonLd = {
  '@context': 'https://schema.org',
  '@type': 'SoftwareApplication',
  name: 'Daily Affirmations - Anicca',
  applicationCategory: 'HealthApplication',
  operatingSystem: 'iOS 16.6+',
  inLanguage: 'ja',
  url: 'https://aniccaai.com/affirmation-app/ja',
  description: metadata.description,
  offers: { '@type': 'Offer', price: '0', priceCurrency: 'USD' },
  downloadUrl: `${APP_STORE_URL_JP}?pt=93486075&ct=affirmation_app_ja&mt=8`,
  sameAs: [APP_STORE_URL_JP],
  publisher: { '@type': 'Organization', name: 'Anicca', url: 'https://aniccaai.com' },
};

const faqLd = {
  '@context': 'https://schema.org',
  '@type': 'FAQPage',
  mainEntity: [
    { '@type': 'Question', name: "Aniccaとは？", acceptedAnswer: { '@type': 'Answer', text: "Aniccaは、難しい日に読む短いカードを届けるiPhoneのアファメーションアプリです。自己批判、考えすぎ、不安など、支えが欲しいテーマを選ぶと、選んだ時間に短い一行が届きます。ストリークも点数もありません。医療ではなく、日常のサポートの道具です。" } },
    { '@type': 'Question', name: "カードはどう受け取りますか？", acceptedAnswer: { '@type': 'Answer', text: "支えが欲しいテーマを選び、日中に届けてほしい場合はiPhoneで通知を許可します。許可は「設定」でいつでも変えられます。ロック画面にウィジェットを置けば、スマホを手に取ったときに新しい一行がそこにあります。設定したあとは、アプリを開かなくても使えます。" } },
    { '@type': 'Question', name: "Aniccaの意味は？", acceptedAnswer: { '@type': 'Answer', text: "パーリ語で「無常」、物事は移り変わるという意味です。今いる感情も含めて、です。アプリのやさしい言葉の背景にある考え方です。カードは、前向きでいろという命令ではなく、短く、具体的で、信じられる一文になるように書いています。社名も同じ言葉です。" } },
    { '@type': 'Question', name: "料金は？", acceptedAnswer: { '@type': 'Answer', text: "ダウンロードは無料です。Anicca Premiumは米国価格で年額 $59.99、3日間の無料トライアル付きです。利用できるプラン、地域ごとの料金、更新条件は、支払う前の購入画面で確認できます。国ごとの価格は、記事ではなく、その画面を見てください。" } },
    { '@type': 'Question', name: "対応するiPhoneは？", acceptedAnswer: { '@type': 'Answer', text: "iOS 16.6以降に対応しています。これは2026年11月29日時点のApp Store表示（バージョン1.11.2）です。そのOSを動かせない古いiPhoneには対応していません。ダウンロード前に、最新の対応条件を商品ページで確認してください。" } },
    { '@type': 'Question', name: "プライバシーについてはどこで確認できますか？", acceptedAnswer: { '@type': 'Answer', text: "App Storeの商品ページと、このサイトからプライバシーポリシーを開けます。データの取り扱いの詳細は、その文書を読んでください。このアプリは、ソーシャルフィードや公開プロフィールなしでカードを使えるように作っています。" } },
  ],
};

export default function Page() {
  return (
    <>
      <JsonLd data={jsonLd} />
      <JsonLd data={faqLd} />
      <AffirmationLanding locale="ja" />
      <nav aria-label="ガイドと会社情報" style={{ maxWidth: 960, margin: "0 auto", padding: "24px 16px 48px" }}><h2>ガイドと会社情報</h2><ul><li><a href="/affirmation-app/ja/a">悩み別アファメーションガイド</a></li><li><a href="/about/ja">Aniccaについて</a></li></ul></nav>
    </>
  );
}
