# Reproduce (authorized research environment)
Python 3.14.7, NumPy 2.4.4, standard library SQLite. Obtain tree.json using:
```sh
gh api 'repos/OpenNeuroDatasets/ds004602/git/trees/14f332fc0b94fedb57f224b9ecb2ed3dcd2a6137?recursive=1' > tree.json
mkdir -p models/manager/product
gh api 'repos/Daisuke134/anicca/contents/models/manager/product/twin_memory.py?ref=8cff7970f65e70c794bfb8a96e31c9026ee25585' --jq .content | base64 -d > models/manager/product/twin_memory.py
```
Use the authorized frozen params.json from anicca-ops commit 5a6413f8da837541a511a423933900583feabeb5, files/research-evidence/joint-accuracy-rt-20261215/params.json. No new training. Verify checksum recorded in protocol. Run experiment.py and audit.py with the same Python; repeat experiment.py using -O and compare receipt JSON excluding seconds. Data files are fetched in memory, checked against Git blob identifiers, no participant records written to public artifacts. No raw EEG or participant attributes. Use the appropriate base64 decoding flag for OS (macOS -D). Results are diagnostics, not validated omission classification.
