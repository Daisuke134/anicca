import JsonLd from '@/components/JsonLd';
import { Section } from '@/components/site/taste/Section';

// Sign-ups are paused (also refused in netlify/functions/income-signup.js and income-apply.js).
// Reopen only when settled revenue can pay the people already in line.
const incomeLd = {
  '@context': 'https://schema.org',
  '@type': 'WebPage',
  name: 'Anicca Basic Income (paused)',
  url: 'https://aniccaai.com/income',
};

export default function Page() {
  return (
    <main>
      <JsonLd data={incomeLd} />
      <Section className="pt-24">
        <div className="max-w-[60ch] space-y-5 text-[16px] leading-relaxed text-[hsl(var(--text-secondary))]">
          <h1 className="font-display text-[34px] leading-tight text-[hsl(var(--text-primary))] sm:text-[48px]">
            Basic income sign-ups are paused
          </h1>
          <p>
            We wanted to share what Anicca earns. Anicca does not earn enough to do that today, so we
            are not taking new sign-ups, and we no longer ask for bank or wallet details here.
          </p>
          <p>
            If you already signed up, please do not count on receiving money. To have your details
            removed, write to{' '}
            <a href="mailto:anicca-agent@inkboxmail.com?subject=Remove%20my%20details" className="text-[hsl(var(--gold))] underline">
              anicca-agent@inkboxmail.com
            </a>
            .
          </p>
          <div lang="ja" className="space-y-3 border-t border-[hsl(var(--border))] pt-5">
            <p>
              ベーシックインカムの受付は止めています。いまのアニッチャには、お渡しできるだけの収入がありません。
              口座やウォレットの情報も、ここではお聞きしません。
            </p>
            <p>登録済みの方は、受け取れるものとして予定に入れないでください。登録した情報の削除は、上のメールで受け付けます。</p>
          </div>
        </div>
      </Section>
    </main>
  );
}
