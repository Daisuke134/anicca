import AffirmationLanding from '@/components/affirmation/AffirmationLanding';
import JsonLd from '@/components/JsonLd';

export const metadata = {
  title: "Anicca｜シミュレーションで介入する。まずは無料のiPhoneアプリから",
  description:
    "Aniccaは、シミュレーションで適切な人に適切なタイミング・手段で介入することをめざします。いまの無料iPhoneアプリ（現在のApp Store版）は、回答をもとに言葉を選び、アニッチャが決めたタイミングで通知します。シミュレーションで選ぶ部分はこれからです。",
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
    { '@type': 'Question', name: "Aniccaとは？", acceptedAnswer: { '@type': 'Answer', text: "Aniccaは、シミュレーションにもとづいて、適切な人に、適切なタイミングと手段で介入することをめざしています。いまのiPhoneアプリ（現在のApp Store版）は、最初の質問への回答をもとに短い言葉を選び、アニッチャが決めたタイミングで通知します。シミュレーションで「誰に・いつ・どの手段で」を選ぶ部分は、これからです。医療ではなく、日常のサポートの道具です。" } },
    { '@type': 'Question', name: "カードはどう受け取りますか？", acceptedAnswer: { '@type': 'Answer', text: "支えが欲しいテーマを選び、日中に届けてほしい場合はiPhoneで通知を許可します。許可は「設定」でいつでも変えられます。ロック画面にウィジェットを置けば、スマホを手に取ったときに新しい一行がそこにあります。設定したあとは、アプリを開かなくても使えます。" } },
    { '@type': 'Question', name: "Aniccaの意味は？", acceptedAnswer: { '@type': 'Answer', text: "パーリ語で「無常」、物事は移り変わるという意味です。今いる感情も含めて、です。アプリのやさしい言葉の背景にある考え方です。カードは、前向きでいろという命令ではなく、短く、具体的で、信じられる一文になるように書いています。社名も同じ言葉です。" } },
    { '@type': 'Question', name: "料金は？", acceptedAnswer: { '@type': 'Answer', text: "ダウンロードは無料です。Anicca Premiumは米国価格で年額 $59.99、3日間の無料トライアル付きです。利用できるプラン、地域ごとの料金、更新条件は、支払う前の購入画面で確認できます。国ごとの価格は、記事ではなく、その画面を見てください。" } },
    { '@type': 'Question', name: "対応するiPhoneは？", acceptedAnswer: { '@type': 'Answer', text: "iOS 16.6以降に対応しています。これは2026年11月29日時点のApp Store表示（バージョン1.11.2）です。そのOSを動かせない古いiPhoneには対応していません。ダウンロード前に、最新の対応条件を商品ページで確認してください。" } },
    { '@type': 'Question', name: "プライバシーについてはどこで確認できますか？", acceptedAnswer: { '@type': 'Answer', text: "App Storeの商品ページと、このサイトからプライバシーポリシーを開けます。データの取り扱いの詳細は、その文書を読んでください。このアプリは、ソーシャルフィードや公開プロフィールなしでカードを使えるように作っています。" } },
    { '@type': 'Question', name: "気分が落ちているとき、何をすればいい？", acceptedAnswer: { '@type': 'Answer', text: "「もっと元気になってから」と待たずに、小さくやさしいことを一つ。Aniccaは、アニッチャが決めた時間に短く具体的な言葉をiPhoneへ届けます。つらい瞬間に言葉が届くように作っています。医療の代わりではなく、日常のサポートの道具です。" } },
    { '@type': 'Question', name: "自己肯定感が低いとき、どのアプリがいい？", acceptedAnswer: { '@type': 'Answer', text: "大きなライブラリと実績を重視するなら I am – Daily Affirmations が無難です（2026年11月30日時点で評価741,077件・4.83）。「アプリを入れても開かなくなる」のが悩みなら、Aniccaは開かれるのを待たず、短い一行を通知で届ける設計です。ストリークも点数もありません。" } },
    { '@type': 'Question', name: "夜、考えすぎを止めるには？", acceptedAnswer: { '@type': 'Answer', text: "すべての結末を頭の中で繰り返す代わりに、思考を一度置ける場所を作ります。Aniccaは「考えすぎ」「自己否定」「不安」などの悩みを選ぶと、夜も含めて短いカードを通知で届け、渦ではなく一文を持てるようにします。つらい状態が続くときは専門家に相談を。" } },
    { '@type': 'Question', name: "Aniccaは無料？", acceptedAnswer: { '@type': 'Answer', text: "App Storeからのダウンロードは無料です。Anicca Premiumは米国価格で年額 $59.99、3日間の無料トライアル付き。地域ごとの料金・他のプラン・更新条件は、支払う前の購入画面に表示されます。無料のダウンロードだけでもカードは届きます。" } },
  ],
};

export default function Page() {
  return (
    <>
      <JsonLd data={jsonLd} />
      <JsonLd data={faqLd} />
      <AffirmationLanding locale="ja" />
      <nav aria-label="ガイドと会社情報" style={{ maxWidth: 960, margin: "0 auto", padding: "24px 16px 48px" }}><h2>ガイドと会社情報</h2><ul><li><a href="/affirmation-app/ja/a">悩み別アファメーションガイド</a></li><li><a href="/best-affirmation-apps">アファメーションアプリおすすめ比較</a></li><li><a href="/ja/best-affirmation-apps">アファメーションアプリ比較（日本語）</a></li><li><a href="/compare/anicca-vs-i-am/">Anicca vs I am</a></li><li><a href="/compare/anicca-vs-thinkup/">Anicca vs ThinkUp</a></li><li><a href="/about/ja">Aniccaについて</a></li></ul></nav>
      <p style={{ maxWidth: 960, margin: "0 auto", padding: "0 16px 48px", fontSize: 14 }}>最終更新 <time dateTime="2026-11-30">2026年11月30日</time>。</p>
    </>
  );
}
