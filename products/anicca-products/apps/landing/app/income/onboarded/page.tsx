/* eslint-disable react/no-unescaped-entities */
import Link from 'next/link';

export const metadata = {
  title: 'Anicca Basic Income — Paused',
  description: 'Sign-ups for Anicca Basic Income are paused.',
};

export default function Page() {
  return (
    <main className="mx-auto max-w-2xl px-6 py-20 text-center text-foreground">
      <p className="mb-6 text-sm">
        <Link href="/en" className="text-muted-foreground underline transition-colors hover:text-foreground">
          ← Back to Anicca
        </Link>
      </p>

      <h1 className="text-4xl font-bold md:text-5xl">Basic income is paused.</h1>

      <p className="mt-6 text-lg text-muted-foreground">
        Anicca does not earn enough to pay a basic income today, so please do not count on receiving
        money. To have your details removed, write to{' '}
        <a href="mailto:anicca-agent@inkboxmail.com?subject=Remove%20my%20details" className="underline">
          anicca-agent@inkboxmail.com
        </a>
        .
      </p>

      <Link
        href="/en"
        className="mt-8 inline-block rounded-xl bg-foreground px-6 py-3 text-sm font-semibold text-background transition-opacity hover:opacity-90"
      >
        Back to the home page
      </Link>
    </main>
  );
}
