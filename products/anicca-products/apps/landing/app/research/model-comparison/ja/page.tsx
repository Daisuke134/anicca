import ModelComparisonBody from '../ModelComparisonBody';

export const metadata = {
  title: 'モデル比較ベンチマーク | Anicca リサーチ',
  description: '同じ課題・同じプロンプトでモデルを比べるベンチマーク。データが揃い次第、結果・方法・注意点をここに公開します。',
  alternates: { canonical: 'https://aniccaai.com/research/model-comparison/ja' },
};

const jsonLd = "{\"@context\": \"https://schema.org\", \"@type\": \"WebPage\", \"name\": \"モデル比較ベンチマーク\", \"description\": \"同じ課題・同じプロンプトでモデルを比べるベンチマーク。結果は準備中で、データが揃い次第、結果・方法・注意点をここに公開します。\", \"url\": \"https://aniccaai.com/research/model-comparison/ja\", \"inLanguage\": \"ja\", \"isPartOf\": {\"@type\": \"WebSite\", \"name\": \"Anicca\", \"url\": \"https://aniccaai.com\"}, \"publisher\": {\"@type\": \"Organization\", \"name\": \"Anicca\", \"url\": \"https://aniccaai.com\"}}";

export default function Page() {
  return (
    <>
      <script type="application/ld+json" dangerouslySetInnerHTML={{ __html: jsonLd }} />
      <ModelComparisonBody lang="ja" />
    </>
  );
}
