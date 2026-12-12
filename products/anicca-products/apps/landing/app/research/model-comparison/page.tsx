import ModelComparisonBody from './ModelComparisonBody';

export const metadata = {
  title: 'Model comparison benchmark | Anicca Research',
  description: 'Benchmark comparing models on the same tasks and prompts. Results, method and caveats publish here when the data is in.',
  alternates: { canonical: 'https://aniccaai.com/research/model-comparison' },
};

const jsonLd = "{\"@context\": \"https://schema.org\", \"@type\": \"WebPage\", \"name\": \"Model comparison benchmark\", \"description\": \"Benchmark comparing models on the same tasks and prompts. Results, method and caveats publish here when the data is in. Results are pending.\", \"url\": \"https://aniccaai.com/research/model-comparison\", \"inLanguage\": \"en\", \"isPartOf\": {\"@type\": \"WebSite\", \"name\": \"Anicca\", \"url\": \"https://aniccaai.com\"}, \"publisher\": {\"@type\": \"Organization\", \"name\": \"Anicca\", \"url\": \"https://aniccaai.com\"}}";

export default function Page() {
  return (
    <>
      <script type="application/ld+json" dangerouslySetInnerHTML={{ __html: jsonLd }} />
      <ModelComparisonBody lang="en" />
    </>
  );
}
