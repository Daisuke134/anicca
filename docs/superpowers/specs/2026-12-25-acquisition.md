# Bringing people to Anicca (iPhone)

Status: design. Nothing here is live. Screens in the walk-through are samples.
Works with [the growth loop](2026-12-25-growth-loop.md) and [the proactive elder](2026-12-25-ios-proactive-elder.md).

## Where people are lost

| Step | Count | Period and source |
|---|---:|---|
| TikTok views, 11 Anicca accounts | 64,474 | 7 days, anicca-ops `team/metrics/ACCOUNTS-BOARD.md`, 2026-12-08 |
| App Store link taps from TikTok | 1 | 14 days, `team/metrics/installs-by-channel-latest.md`, 2026-12-16 |
| App Store link taps from X | 28 | same |
| Product page views | 17 | 2026-12-17 to 23, Apple |
| First-time downloads | 4 | same; source unknown |

The periods differ, so do not divide one row by another. The narrowest step is video to store.
A search for アニッチャ or anicca returns the app first. 仏教 is 59th; 瞑想, 不安 and 執着 are not in the results read (iTunes Search API, 2026-12-25, approximate).

## One path

1. **Short video.** One worry, one teaching, then the elder says its name. The name is what the viewer can search when there is no link to tap.
2. **One breath on the web**, before any install or sign-up. Then the store, with `ct`.
3. **Store page** with the same face and promise.
4. **First opening.** iOS does not tell the app which video a person came from. Show the same worries; one tap continues.
5. **After a sit, pass the breath on.** The person decides. No reward, no reminder to share. The friend starts at step 2.

## Store text for the next version (not 1.12.9, which is in review)

Japanese keywords use 30 of 100 characters. Proposed, 84 characters:

`ヴィパッサナー,テーラワーダ,五戒,善行,気づき,説法,法話,ブッダ,お坊さん,執着,手放す,不安,怒り,後悔,嫉妬,眠れない,マインドフルネス,呼吸,習慣,煩悩,慈悲`

瞑想 and 仏教 leave the field because the subtitle already holds them. First screenshot: the elder speaks first. Take it from a shipped build only.

## Store pictures for the next version

Not for 1.12.9, which is in review. Samples: [`assets/store-next/`](assets/store-next/) (Japanese and English).

| # | Japanese | English | Screen |
|---|---|---|---|
| 1 | 手放す練習を、長老と毎日 | Learn to let go, one teaching a day | morning sermon, the cracked glass |
| 2 | ふと我に返る、気づきの鐘 | A bell that brings you back | notification on the lock screen |
| 3 | 一分だけ、いっしょに座る | Sit together for one minute | guided sit |
| 4 | 休んでも、水は減らない | Miss a day. Your water stays. | water jar, day 7 |

- One promise per picture, readable at 130 px wide. Never two neighbours with the same colour and layout. Show screens in use, not empty ones.
- The samples come from the prototype. Retake all of them from the finished build before submitting: [Apple approves a set only when most pictures show the app in use](https://developer.apple.com/help/app-review/guideline-reference/2-3-3-screenshots), and the pictures must match the build.
- Too few people visit to split a test. Replace all four, keep the icon the same, compare page views to downloads before and after, and call it a comparison, not proof.

## Work that does not scale, every day

Paul Graham's advice is to [recruit the first users by hand](https://paulgraham.com/ds.html). No record of an interview with a real user was found in either repository. `models/manager/product/hands_on.py` checks the day; it never writes to anyone.

1. **Answer** everyone who wrote to us, in their own words. Never message strangers first.
2. **Ask** one person who agreed: what is hardest, when did it last happen, why was it hard, what did you try, what was wrong with it.
3. **Make** one teaching for one person who asked.
4. **Fix** the one thing that person tripped on. Write the forecast first.
5. **Tell** that story everywhere, without the person in it unless they said yes.

Say it is an AI. Follow each platform's rules. Medicine and danger go to the safety path first. Records hold counts, not names or words.
First group: people in Japan who cannot put the phone down at night. Number to grow: people who practised on three days this week, by 10% a week.

## What the posting queue says

The calendar of 2026-12-24 03:51 JST held 78 posts, 36 of them on teaching accounts. One of the 36 opened with a teaching or practice. TikTok had none scheduled. Thirteen openings were used on more than one account and five still used an old name. The calendar shows only the first 100 characters, so this marks posts to look at, not posts to delete.

`python3 -m models.manager.product.hands_on --calendar <POSTIZ-CALENDAR.md>`

## Simulation and the model card

- **One person:** forecast whether these words help this person put the phone down.
- **Many people:** forecast whether that person passes it on. Below one new person each, spreading stops.
- Both write a forecast before posting and are compared with what happened. Neither decides anything until its forecasts beat a simple baseline.
- **Card:** what it predicts, results next to simple baselines, what it cannot do, how to rerun it. Today our twin scores 0.4056, answering like the average person 0.5205, and the same people asked again 0.7126 (`benchmarks/managerbench/RESULTS.md`).
- `models/manager/release/MODEL_CARD.md` describes weights that are not trained. Publish it only after replacing the plan with results.
- **Promote** with the open benchmark and a weekly forecast-against-result post, losses included.

## One name

Everything people see says Anicca (アニッチャ). Still to change, by each account's owner: Life Manager, AI Ajahn, everfocus-labs, selawmqt, Manageraqo. Display name and picture first, handles only if free. Create no accounts. 本音翻訳 keeps its name. File paths and app identifiers stay.

## Weekly changes

| Week | Change | Better means |
|---|---|---|
| 1 | The elder names itself at the end of TikTok videos | More App Store search visits than the week before |
| 2 | One-breath page beside the direct store link | More first practices |
| 3 | Keywords and first screenshot | More search impressions; higher share opening the page |
| 4 | Pass a breath on, in the app | Friends finish the breath |

Judge by people who finish a first practice, not views. Counts are small, so keep a change only after two weeks in the same direction. Apple does not report the search terms people typed.

## Limits

No paid promotion. No account is stopped. No rating prompt tied to a reward, no invented reviews or numbers, no quote without a checked source, and the elder says it is an AI.
