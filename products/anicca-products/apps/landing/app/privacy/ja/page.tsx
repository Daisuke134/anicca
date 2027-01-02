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
  title: 'プライバシーポリシー | Anicca',
  description: PRIVACY_DESCRIPTION,
  alternates: {
    canonical: 'https://aniccaai.com/privacy/ja',
    types: { 'application/rss+xml': 'https://aniccaai.com/feed.xml' },
  },
  openGraph: {
    title: 'プライバシーポリシー | Anicca',
    description: PRIVACY_DESCRIPTION,
    url: 'https://aniccaai.com/privacy/ja',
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

export default function PrivacyJA() {
  return (
    <main className="container mx-auto max-w-3xl px-4 py-24">
      <h1 className="text-3xl font-bold text-foreground">プライバシーポリシー</h1>
      <p className="mt-6 text-muted-foreground">
        本ポリシーは、iOSアプリ「Anicca」（以下「本サービス」）において、個人情報を含むユーザーデータをどのように取り扱うかを定めるものです。
      </p>

      <h2 className="mt-10 text-xl font-semibold text-foreground">1. 事業者情報</h2>
      <p className="mt-3 text-muted-foreground">成田 大祐（個人事業主） / keiodaisuke@gmail.com</p>

      <h2 className="mt-10 text-xl font-semibold text-foreground">2. 適用範囲</h2>
      <p className="mt-3 text-muted-foreground">
        本ポリシーは、本サービスおよびサポート対応に適用されます。また、本ポリシーへリンクする当方のWebページにも適用されます。
      </p>

      <h2 className="mt-10 text-xl font-semibold text-foreground">3. 取得する情報</h2>
      <ul className="mt-3 list-disc pl-6 text-foreground space-y-2">
        <li>デバイス識別子（identifierForVendor / device-id 等）</li>
        <li>Sign in with Apple を利用する場合のアカウント情報（Appleのユーザー識別子。メール/氏名は提供された場合のみ）</li>
        <li>アプリ内の設定・嗜好（例：選択した問題、言語設定など）</li>
        <li>アプリの利用状況（例：オンボーディング進捗、ペイウォール表示、通知の反応などのイベント）</li>
        <li>サブスクリプション状態（App Store / RevenueCat により管理される情報）</li>
        <li>サポート対応（問い合わせメール等）</li>
      </ul>

      <h3 className="mt-6 text-lg font-semibold text-foreground">実践記録の同期とモデルの学習</h3>
      <p className="mt-3 text-muted-foreground">サーバーへの実践記録の保存：アプリは、端末にあるこれまでの実践記録と、新しい瞑想・五戒（戒ごとの回答を含む）・善行・気づき・夜の振り返りをRailwayのPostgreSQLデータベースに保存します。各記録はAniccaのアカウントまたはゲストIDに紐づき、時刻、長さ、ロケール、アプリのバージョン、ビルドを含みます。この同期では会話や自由記述を送りません。オフライン中の記録は端末に保存して待ち、接続が戻ると送信します。モデルの学習には、初期設定でオフになっている「モデルの学習にも使う」を別途オンにしている間に送信された記録だけを使います。学習への同意を取り消すと、以後の学習から除外します。アプリのメニューで「実践の記録をサーバーに保存」をオフにするか、アカウントを削除すると、サーバー上の実践記録を削除します。オフラインの場合は接続が戻った時に削除を依頼します。</p>

      <h2 className="mt-10 text-xl font-semibold text-foreground">4. 主な取得方法</h2>
      <ul className="mt-3 list-disc pl-6 text-foreground space-y-2">
        <li>ユーザーがアプリに入力した情報</li>
        <li>ユーザーの操作により自動生成されるイベント/ログ</li>
        <li>App Storeおよびサブスクリプション基盤（RevenueCat）から取得する情報</li>
        <li>サポート窓口への問い合わせ内容</li>
      </ul>

      <h2 className="mt-10 text-xl font-semibold text-foreground">5. 利用目的</h2>
      <ul className="mt-3 list-disc pl-6 text-foreground space-y-2">
        <li>本サービスの提供・改善</li>
        <li>ユーザーが許可した通知の配信と、改善のための利用状況分析</li>
        <li>サブスクリプション状態の管理</li>
        <li>不具合解析、セキュリティ対策</li>
        <li>問い合わせ対応および重要なお知らせの送信</li>
      </ul>

      <h2 className="mt-10 text-xl font-semibold text-foreground">6. 第三者提供・委託</h2>
      <p className="mt-3 text-muted-foreground">
        本サービスの提供に必要な範囲で、以下の事業者へ情報を送信する場合があります。
      </p>
      <ul className="mt-3 list-disc pl-6 text-foreground space-y-2">
        <li>Apple（App Store課金、Sign in with Apple、SKAdNetworkアトリビューション等のプラットフォーム機能）</li>
        <li>RevenueCat（サブスクリプション/エンタイトルメント管理）</li>
        <li>Superwall（ペイウォール表示および関連分析）</li>
        <li>Mixpanel（プロダクト分析）</li>
        <li>Singular（モバイル計測/アトリビューション）</li>
        <li>Railway等（APIホスティング、運用ログ）</li>
      </ul>

      <h2 className="mt-10 text-xl font-semibold text-foreground">8. 取得しない情報</h2>
      <p className="mt-3 text-muted-foreground">
        本サービスは、HealthKitデータ、モーション/アクティビティデータ、スクリーンタイムデータにはアクセスしません。
      </p>

      <h2 className="mt-10 text-xl font-semibold text-foreground">9. 保存期間と削除</h2>
      <ul className="mt-3 list-disc pl-6 text-foreground space-y-2">
        <li>端末内の識別子：アプリ削除時にリセットされます（IDFVの挙動）</li>
        <li>認証トークン（存在する場合）：端末内に保存され、ログアウトまたは無効化時に削除されます</li>
        <li>サポート履歴：対応および記録のため合理的な期間保管します</li>
      </ul>

      <h2 className="mt-10 text-xl font-semibold text-foreground">10. 安全管理措置</h2>
      <ul className="mt-3 list-disc pl-6 text-foreground space-y-2">
        <li>安全な通信（HTTPS/TLS）</li>
        <li>適切なアクセス制御および運用監視</li>
      </ul>

      <h2 className="mt-10 text-xl font-semibold text-foreground">11. 利用者の権利</h2>
      <p className="mt-3 text-muted-foreground">
        ユーザーは自身の情報の開示・訂正・利用停止・削除を請求できます。keiodaisuke@gmail.com までご連絡ください。
      </p>

      <h3 className="mt-6 text-lg font-semibold text-foreground">アカウント削除（iOS）</h3>
      <p className="mt-3 text-muted-foreground">
        アプリにアカウント削除機能が提供されている場合、アプリ内のアカウントセクションから削除を完了できます。
      </p>

      <h2 className="mt-10 text-xl font-semibold text-foreground">12. クッキー等</h2>
      <p className="mt-3 text-muted-foreground">
        ランディングページでは分析用Cookieは使用しません。aniccaai.com ではファーストパーティのクッキレス計測（ページパスとファネルイベントの集計のみ）を行い、IPアドレス・端末識別子・個人プロファイルは保存しません。
      </p>

      <h2 className="mt-10 text-xl font-semibold text-foreground">13. 未成年者の利用</h2>
      <p className="mt-3 text-muted-foreground">13歳未満の方は保護者の同意がない限り本サービスを利用できません。</p>

      <h2 className="mt-10 text-xl font-semibold text-foreground">14. 法令等の遵守</h2>
      <p className="mt-3 text-muted-foreground">個人情報保護法その他関連法令・ガイドラインを遵守します。</p>

      <h2 className="mt-10 text-xl font-semibold text-foreground">15. 改定</h2>
      <p className="mt-3 text-muted-foreground">改定する場合は本ページで告知し、重要な変更はアプリ内通知等でお知らせします。</p>

      <h2 className="mt-10 text-xl font-semibold text-foreground">16. 問い合わせ</h2>
      <p className="mt-3 text-muted-foreground">keiodaisuke@gmail.com までご連絡ください。</p>

      <p className="mt-10 text-muted-foreground">
        <a href="/about/ja" className="underline">Aniccaについて →</a>
      </p>

      <p className="mt-12 text-right text-sm text-muted-foreground">最終更新日: 2026年10月9日</p>
    </main>
  );
}










