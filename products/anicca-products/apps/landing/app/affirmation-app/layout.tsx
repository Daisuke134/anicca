import type { Metadata } from 'next';

// Smart App Banner (2026-12-28): iPhone Safari now shows the App Store
// banner on the pages built to send people to the app. The app id is the
// live App Store listing (id6755129214). Set on the segment layout so both
// /affirmation-app and /affirmation-app/ja inherit it; neither page sets
// `itunes` itself, so nothing is overridden.
export const metadata: Metadata = {
  itunes: {
    appId: '6755129214',
  },
};

export default function AffirmationAppLayout({ children }: { children: React.ReactNode }) {
  return <>{children}</>;
}
