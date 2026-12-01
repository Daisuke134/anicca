# Shopping audience calibration diagnostic (GTM06)
UCI dataset 468, CC BY 4.0, https://archive.ics.uci.edu/dataset/468/online ; source ZIP and CSV digests in receipt. No raw rows redistributed.
```sh
curl -fL 'https://archive.ics.uci.edu/static/public/468/online+shoppers+purchasing+intention+dataset.zip' -o shoppers.zip
unzip shoppers.zip
python3 replay.py online_shoppers_intention.csv
```
Actual Mac CPU normal/-O byte-identical. 7605 train, 4725 held Nov/Dec sessions. Purchase observed .206561; global .122551, visitor+weekend .127896, +traffic .138699. Brier .170951/.169675/.166642; rich-global IID bootstrap CI [-.005863,-.002853]. Rich sampling 1000 populations conditional 95% interval [.129524,.148571] misses actual .206561. November observed .253502 vs .135869, December .125072 vs .143611. This is a scoped behavioral proxy, not new survey or human client experiment. Month split not proven chronology; no individual IDs, 125 identical rows retained, no individual cluster CI, no causal or new neural Manager result.

Integration: compare Manager frozen actual arm using same permitted pre-decision context and target outcomes, no PageValues or final-session features. Separate individual Brier/log-loss, population TVD (binary absolute gap), segment macro gaps, calibration, interval coverage and out-of-domain abstention. Never use a narrow simulation Monte Carlo interval as forecast confidence. Future product-research pilot: client-authorized preregistered unseen concepts, matched actual human survey/choice and sample composition, separate treatment-effect evaluation, no claim of representative people without weighting. Reuse TinyTroupe/EDSL native runners where authorized, not demonstrated here. Public benchmark candidate only, independent review remains.
