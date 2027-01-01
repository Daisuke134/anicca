# Polarity transfer diagnostic — 2026-12-22
PARTIAL / NO PROMOTION. Follow-up to #10240; frozen weights from ba05f57850e7b239d914c3ff41a7efd13ae4ae64. Main Skill blob 2241937f20c334db8f95f79a0e1c80dc5817742f.
## Hypothesis and data
Use a global surface-negation feature to address the previous missed negation; compare with frozen ranker, lexical baseline and prior. Eight original fictional scenes, 16 authored candidate lines, 16 paired contexts; development only, not independent holdout or human preference. No third-party data, no raw rehearsal transcripts. Labels are intended state compatibility, not funniness; authors knew hypothesis; no corpus-wide deduplication. Fixed prior weights not refitted. New regex feature and coefficient 2 specified in diagnostic code; no search over coefficient. All 16 retained. GPT-6.2 single-chat authored lines, exact model build/decoding settings unavailable, no independent inference. Candidate order fixed; probability of second candidate. Tie gets half credit.
## Actual local Python execution
python evaluate.py > result.json; python -O evaluate.py > replay.json; cmp result.json replay.json (exit 0). Input SHA256 6f52619a7f99e24ec076e1fd0b825309c07f7530b307de46f8e5f00eaf642cbc, script c5390698d02ee0aaefb918f6df3b55cdafea816dac9767e849b0ae259e10bf72, local result 9ad86a57cd22cec1109aa54ff2ea42ac2371aac3ba385323999233b0e3ffb743. Reproduce with adjacent input and script.
| model | accuracy | NLL | Brier | pairs both correct | ties |
|---|---:|---:|---:|---:|---:|
| prior | .5000 | .693147 | .250000 | 0/8 |16|
| lexical | .6250 | .584571 | .204228 |2/8|0|
| frozen ranker | .6250 | .629470 | .219124 |2/8|0|
| polarity only | .6875 | .480815 | .161579 |3/8|10|
| lexical + polarity | .6875 | .473119 | .165446 |3/8|0|
Explicit 6 contexts: lexical 5/6 vs hybrid 6/6. Remaining 10: both 5/10. Hybrid improvement entirely from explicit negation; both-correct in non-explicit groups 0/5. Quoted speech, entity/scope, implicit state unresolved. No meaningful semantic generalization or humor claim.
## Skill candidate S1.2 / S4
Represent entity, predicate, polarity, attribution and time, not global negative-word flag. Only after stage gates authorize a fictional turn; preserve character and partner's goal; one consequence, yield. Counterexample: a recording saying no broadcast is not actual absence of broadcasting; entrance and exit have opposite states. Dependencies S0/S1.1/S1.2/S2.1/S3.1. Evaluate independent semantic encoder/native generation with scope/quoted/synonym controls, fixed stage regression, blinded ratings and real partner/voice; no promotion based on surface markers. Record feedback immediately in evidence branch; no changes to approved Skill/scripts.
## Research and rights
JNLI-Neg https://github.com/asahi-y/JNLI-Neg (data CC-BY-SA-4.0, code Apache-2.0; not downloaded/redistributed). HumorGen EMNLP Oct 2026 https://aclanthology.org/2026.emnlp-main.808/ reports SFT above DPO/O-GRPO in their experiment; not reproduced. Oogiri-Master https://arxiv.org/abs/2512.21494 and six-axis https://arxiv.org/abs/2511.09133 reference only. Repo MIT software license; generated candidate data release review pending. Research site source products/anicca-products/apps/landing/app/research/page.tsx verified; publish OFF.
## Blockers
Desktop Commander monthly usage paused, device online; local torch available but transformers/tokenizers/model cache absent, HF DNS failed. No LLM generation calls to separate model, no SFT/DPO, no independent human/judge/voice/audience or fixed stage regression. $0 new paid compute, no production changes or external auto-posts.
