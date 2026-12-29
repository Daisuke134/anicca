# Anicca open dashboard — offline edition

[Live dashboard](https://aniccaai.com/open/) · [Source revision](https://github.com/Daisuke134/anicca-products/blob/bcef2ac77b50b3db205ec80c84bc27fe4980fc3f/company.json) · CC BY 4.0

Snapshot at 2026-12-29 17:42 JST. **81 of 120 tracked tasks complete, 39 remaining.**
These are work items grouped by the dashboard. They do not count roadmap
milestones or measure the effects of an intervention.

| Work area | Complete | Total |
| --- | ---: | ---: |
| App | 22 | 30 |
| Growth | 2 | 7 |
| Operations | 15 | 22 |
| Social media | 8 | 15 |
| Users and brand | 10 | 10 |
| Comedy | 4 | 7 |
| Finance | 10 | 14 |
| Legal | 6 | 7 |
| Research | 4 | 5 |
| Next app version | 0 | 3 |

## App activity through 2026-12-28

Each window counts distinct IDs that opened the app, excluding IDs marked
as tests. The windows overlap. Adding them would count some IDs repeatedly.

| Window | Active IDs | Goal |
| --- | ---: | ---: |
| 1 day | 4 | 5 |
| 7 days | 13 | 18 |
| 28 days | 72 | 95 |

## Reproduce the snapshot

The tables are readable offline. This optional Python 3 check fetches the
pinned public source, verifies its bytes and prints the rows in source order.
The live page updates independently. This edition omits individual activity
and task descriptions.

```python
import hashlib
import json
import urllib.request

revision = "bcef2ac77b50b3db205ec80c84bc27fe4980fc3f"
url = f"https://raw.githubusercontent.com/Daisuke134/anicca-products/{revision}/company.json"
with urllib.request.urlopen(url, timeout=30) as response:
    raw = response.read()
if hashlib.sha256(raw).hexdigest() != "cbd61cb50ad3d0bd37819430a316e2c78eff71c039c5813c08c65623d9b2a28f":
    raise ValueError("Unexpected source bytes")
data = json.loads(raw)
print(data["at"])
groups = data["groups"]
for row in groups:
    print(row["h"], row["done"], row["all"])
done = sum(row["done"] for row in groups)
total = sum(row["all"] for row in groups)
print(done, total, total - done)
for row in data["numbers"][:3]:
    print(row["at"], row["name"], row["now"], row["goal"])
```
