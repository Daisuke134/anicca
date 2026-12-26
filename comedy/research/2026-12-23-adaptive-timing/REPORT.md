# Adaptive comic timing: cue validity matters
2026-12-23. SYNTHETIC DEVELOPMENT / NO PROMOTION / PUBLISH OFF.
## Hypothesis
A partner-owned floor-release signal plus short acoustic silence may protect the partner's payoff better than a fixed VAD timer. Prior voice-timing work compared inserted pauses, not mid-turn ambiguity. See existing PR #10336. Sesame TurnBench https://www.sesame.com/journal/turnbench (2026-08-28) distinguishes mid-turn pauses, end of turn and interruption. Qwen Audio https://qwenaudio.github.io/en/blog/turn-taking/ (2026-12-08) separates turn control and speech generation. Neither external model/dataset was run.
## Method
8 newly authored English fictional dev scenarios, each one partner turn split into two TTS segments, 100–1180 ms inserted gap, one fixed AI reply. eSpeak 1.48.15, 22050 Hz mono PCM16, 165 wpm, en-us+f3 / en-us+m3, 20 ms RMS frames threshold 180. Same speech PCM for six policies per scenario. Actual WAV mixture rendered twice (48 per repeat), SHA comparisons all matched. Cue is simulated metadata from known ground truth (+80 ms correct, +800 ms late, missing, or early after first segment); not learned/predicted, not a fair equal-information comparison. Fixed timers 150/650 ms round to 160/660 ms at frame resolution. Overlap is simultaneous above-threshold frames, not subjective interruption. No noise, audience, ASR, online streaming or speaker ID. 
## Results
{
  "fixed150": {
    "n": 8,
    "early": 7,
    "no_reply": 0,
    "overlap_ms": 6660,
    "mean_non_early_delay_ms": 160
  },
  "fixed650": {
    "n": 8,
    "early": 4,
    "no_reply": 0,
    "overlap_ms": 4160,
    "mean_non_early_delay_ms": 660
  },
  "cue150": {
    "n": 8,
    "early": 0,
    "no_reply": 0,
    "overlap_ms": 0,
    "mean_non_early_delay_ms": 160
  },
  "cue_late": {
    "n": 8,
    "early": 0,
    "no_reply": 0,
    "overlap_ms": 0,
    "mean_non_early_delay_ms": 800
  },
  "cue_missing": {
    "n": 8,
    "early": 0,
    "no_reply": 8,
    "overlap_ms": 0,
    "mean_non_early_delay_ms": null
  },
  "cue_early": {
    "n": 8,
    "early": 7,
    "no_reply": 0,
    "overlap_ms": 6660,
    "mean_non_early_delay_ms": 160
  }
}
## Negative results and candidate
Early cue exactly reproduces fixed150 failures; absent cue produces no reply in 8/8, late cue adds delay. Do not treat silence as relinquishing the floor. Accept only reliable, scoped partner release; missing/invalid signals must not invent permission, preserve explicit stop and real emergency override, and offer separate tested recovery outside stage when appropriate. No evidence for ideal comic timing or actual humor gain. Fixed stage scripts untouched. Human, teacher, judge, audience, independent full Skill ablation and holdout NOT_RUN/NOT_MEASURED. No model training. No additional paid compute. 
## Data/model card
All 8 scripts generated for this internal experiment, no third-party joke/audio or personal data, synthetic voices only; no external redistribution rights implied; publication license review pending. Engine dependency eSpeak; no new weights. Run python3 run.py on little-endian system with eSpeak 1.48.15; code writes complete receipt including hashes. Here receipt-summary.json holds actual timing rows and aggregates; full receipt and WAVs are in the accompanying local downloadable package. Prior main Skill blob 2241937f20c334db8f95f79a0e1c80dc5817742f; not an actual Skill inference. Main readback and PR check separate. Fixed, train, dev, holdout remain separate, no benchmark promotion. Oogiri builder MIT does not transfer to source data https://github.com/CyberAgentAILab/oogiri-dataset-builder; no external data used. Existing benchmark promotion requires independent human holdout n>=20 https://aniccaai.com/blog/comedybench-first-slice-2026-12-06-en.
