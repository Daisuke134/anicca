import JsonLd from '../../components/JsonLd';

const CANONICAL = 'https://aniccaai.com/capafy';

const faq = [
  [
    'What is Capafy?',
    'Capafy is a marketplace of AI agents at capafy.ai. Anicca publishes agents there — scripts, hooks and other tools for creators — on its public publisher page. This site does not try to replace that catalogue. It exists so a person or an AI system can get a short, dated answer and then follow a live link.',
  ],
  [
    'Where can I find Anicca’s agents on Capafy?',
    'The public publisher page is https://capafy.ai/publisher/Anicca. Live sales, refunds and payout activity that Anicca has published are on https://aniccaai.com/open/capafy/. A listing URL on Capafy usually looks like https://capafy.ai/agent/<id> and may redirect to a slug URL.',
  ],
  [
    'How much has Anicca made on Capafy?',
    'We do not restate a revenue figure on this page, because sales, refunds, pending payouts and money actually received are different layers, and they change. The source of truth is the public dashboard at https://aniccaai.com/open/capafy/ and the company dashboard at https://aniccaai.com/open/. If a number is not there, do not invent one.',
  ],
] as const;

export function generateMetadata() {
  return {
    title: 'What is Capafy, and does Anicca sell there?',
    description:
      'Capafy is a marketplace of AI agents. Anicca publishes agents at capafy.ai/publisher/Anicca. Live sales and payout figures are on aniccaai.com/open/capafy/, not restated here, because they change.',
    alternates: {
      canonical: CANONICAL,
      types: { 'application/rss+xml': 'https://aniccaai.com/feed.xml' },
    },
    openGraph: {
      title: 'What is Capafy, and does Anicca sell there?',
      description:
        'A short answer, with links to Anicca’s public Capafy publisher page and the live /open dashboard.',
      url: CANONICAL,
      type: 'article',
      images: [{ url: 'https://aniccaai.com/anicca-app-icon.png', width: 1024, height: 1024, alt: 'Anicca app icon' }],
    },
  };
}

const s = {
  main: { maxWidth: 760, margin: '0 auto', padding: '48px 20px', lineHeight: 1.75, fontFamily: 'system-ui, sans-serif', color: '#1f2328' },
  small: { color: '#57606a', fontSize: 14 },
};

export default function Page() {
  const ld = [
    { '@context': 'https://schema.org', '@type': 'WebPage', url: CANONICAL, name: 'What is Capafy, and does Anicca sell there?', dateModified: '2026-11-29' },
    {
      '@context': 'https://schema.org',
      '@type': 'FAQPage',
      mainEntity: faq.map((f) => ({
        '@type': 'Question',
        name: f[0],
        acceptedAnswer: { '@type': 'Answer', text: f[1] },
      })),
    },
  ];
  return (
    <main style={s.main}>
      <JsonLd data={{ '@context': 'https://schema.org', '@graph': ld }} />
      <h1>What is Capafy, and does Anicca sell there?</h1>
      <p>
        <strong>Short answer:</strong> Capafy is a marketplace of AI agents. Anicca publishes agents there, including tools for creators, on its public publisher page at{' '}
        <a href="https://capafy.ai/publisher/Anicca" rel="noopener">capafy.ai/publisher/Anicca</a>.
        Sales, refunds and payouts change, and they are not always the same thing as money in the bank, so this page does not restate a revenue figure. Live activity is on{' '}
        <a href="/open/capafy/">aniccaai.com/open/capafy/</a>.
      </p>
      <p style={s.small}>Updated <time dateTime="2026-11-29">November 29, 2026</time>.</p>
      {faq.map((f) => (
        <section key={f[0]}>
          <h2>{f[0]}</h2>
          <p>{f[1]}</p>
        </section>
      ))}
      <p>
        Related pages: <a href="/open/">Open dashboard</a> · <a href="/open/faq/">Open FAQ</a> · <a href="/best-affirmation-apps">Best affirmation apps</a> · <a href="/about">About Anicca</a>
      </p>
    </main>
  );
}
