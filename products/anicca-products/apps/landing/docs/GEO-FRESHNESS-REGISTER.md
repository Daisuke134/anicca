# GEO Freshness Register — aniccaai.com citable pages

**Rule (Tactic 5, `files/geo-chatgpt-citation-plan-2026-11-29.md`):** pages updated with a *new fact* are cited roughly 2× more than stale pages (SE Ranking). Update each page below at least every 3 months with a **genuinely new** fact, statistic, screenshot, or section — never a date-only change. When a page is updated, change its "Last substantive update" date here in the same commit.

Source of every number on these pages must be `team/PROOF-NUMBERS.md` (anicca-ops) or a dated live read (iTunes Lookup API, `/open` snapshot), never invented.

| # | Page (canonical) | Type | Last substantive update | Next due | What changed last | Owner lane |
|---|---|---|---|---|---|---|
| 1 | /affirmation-app | product + Q&A + stats | 2026-11-30 | 2027-02-28 | Tactic 1 question→40-60-word answer blocks; Tactic 2 sourced stat grid (iTunes 30 Nov 2026) | GEO improvement loop |
| 2 | /affirmation-app/ja | product + Q&A + stats (JA) | 2026-11-30 | 2027-02-28 | Tactic 1/2 mirror in Japanese; Tactic 7 JA parity | GEO improvement loop |
| 3 | /best-affirmation-apps | best-X roundup | 2026-11-29 | 2027-02-27 | Question-first H1/H2 + 6-app dated comparison + ES translation (commit 5c8af56) | article publish lane |
| 4 | /ja/best-affirmation-apps | best-X roundup (JA) | 2026-11-29 | 2027-02-27 | Question-first JA roundup (commit 5c8af56) | article publish lane |
| 5 | /es/best-affirmation-apps | best-X roundup (ES) | 2026-11-29 | 2027-02-27 | New ES translation (commit 5c8af56) | article publish lane |
| 6 | /best-affirmation-apps-for-morning-anxiety | best-X (new) | 2026-11-30 | 2027-02-28 | New page: morning-anxiety best-X, 6 apps, dated iTunes numbers, Anicca last | GEO improvement loop |
| 6b | /ja/best-affirmation-apps-for-morning-anxiety | best-X (JA, new) | 2026-11-30 | 2027-02-28 | Tactic 7 JA-first parity of the morning-anxiety best-X, dated iTunes numbers, reciprocal hreflang | GEO improvement loop |
| 7 | /compare/anicca-vs-i-am | X vs Y | 2026-11-30 | 2027-02-28 | T1130-1040: fresh iTunes Lookup (I am 741,077 @ 4.83) + live /open ($61.78 Nov-to-date) replace stale 740,938/4.8 and $31.81; source read-date + I am version corrected; WebPage dateModified schema added | GEO improvement loop |
| 8 | /compare/anicca-vs-thinkup | X vs Y | 2026-11-30 | 2027-02-28 | T1130-1040: fresh iTunes Lookup (ThinkUp 7,525 @ 4.75) + live /open ($61.78 Nov-to-date) replace stale 4.7 and $31.81; source read-date corrected; WebPage dateModified schema added | GEO improvement loop |
| 9 | /compare/anicca-vs-innertune | X vs Y (new) | 2026-11-30 | 2027-02-28 | T1130-1040: false "$24 MRR / 7 subs" citation replaced with the live /open total $12.34; WebPage dateModified schema added; dated iTunes numbers (12,348 @ 4.85) kept; Anicca version corrected 1.11.2→1.11.3 (live iTunes Lookup 2026-11-30) + reciprocal hreflang to /ja | GEO improvement loop |
| 10 | /ja/compare/anicca-vs-i-am | X vs Y (JA, new) | 2026-11-30 | 2027-02-28 | T1130-1040 Tactic 7: full Japanese twin of the I am comparison — question→answer FAQ, dated iTunes (741,077 @ 4.83) + live /open figures, reciprocal hreflang to EN | GEO improvement loop |
| 11 | /ja/compare/anicca-vs-thinkup | X vs Y (JA, new) | 2026-11-30 | 2027-02-28 | Tactic 7 JA parity: ThinkUp own-voice comparison in Japanese (7,525 @ 4.75), reciprocal hreflang | GEO improvement loop |
| 12 | /ja/compare/anicca-vs-innertune | X vs Y (JA, new) | 2026-11-30 | 2027-02-28 | Tactic 7 JA parity: Innertune audio vs delivered-word comparison in Japanese (12,348 @ 4.85), reciprocal hreflang | GEO improvement loop |
| 13 | /faq | FAQ hub | 2026-11-29 | 2027-02-27 | Expanded Q&As to 40-60 word sourced answers (commit 5c8af56) | GEO improvement loop |
| 14 | /open/faq | dashboard FAQ (new) | 2026-11-29 | 2027-02-27 | New page (commit 5c8af56) | open/dashboard lane |
| 15 | /ai-monk-database | database hub | 2026-11-29 | 2027-02-27 | Question-first intro (commit 5c8af56) | article publish lane |

## How to use this register (GEO improvement loop)

1. Each hourly GEO run: pick the most-overdue row, or one whose Next due is within 14 days.
2. Ship **one** genuinely new fact/stat/section to that page — pull the number from a live read this cycle (e.g. a fresh iTunes Lookup or `/open` snapshot), not a stale figure.
3. If the new number differs from the page, update the page **and** the "Last substantive update" + "What changed last" columns here in the same commit.
4. Never tick a row for a date-only edit — the citation uplift comes from new substance.
5. Add any new citable page (e.g. a future best-X or X-vs-Y) as a row the same day it ships.
