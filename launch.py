"""Print listing drafts and an attribution checklist; never publish or purchase."""

import json
from pathlib import Path

from uagents_core.identity import Identity

from app import PROFILES, seeds

print("Rival Watcher | Intelligence\n")
print(
    "Rival Watcher turns a company name into a seven-day competitive brief with linked evidence. Three Fetch.ai agents collect headlines, group repeats and propose next steps with transparent priority scores."
)
keys = seeds()
for i, (role, job) in enumerate(PROFILES.items()):
    print(
        f"\nRival Watcher {role} | Fetch.ai | Intelligence | suggested: {0 if i < 2 else 5} credits"
    )
    print(job, "\nTest prompt: Watch Anthropic")
    print(Identity.from_seed(keys[role], 0).address)
print(
    "\nStart .venv/bin/python app.py --mailbox and connect each inspector to Agentverse. Confirm all three answer on ASI:One before listing."
)
print("https://hackathons.crewbasecollective.com/marketplace")
path = Path("purchases.json")
if not path.exists():
    print(
        "No imports. Create purchases.json as an array of source records from real purchases, e.g.:"
    )
    print(
        json.dumps(
            [
                {
                    "company": "Company name",
                    "creation": "Listing name",
                    "creator": "Builder name",
                    "headline": "Original headline",
                    "url": "https://example.org/story",
                    "timestamp": "Replace with integer Unix publication seconds",
                }
            ],
            indent=2,
        )
    )
else:
    entries = json.loads(path.read_text())
    pairs = {(r["creator"], r["creation"]) for r in entries}
    for creator, name in sorted(pairs):
        print(f"- {name} by {creator}")
    print(
        len(pairs),
        "declared creations from",
        len({p[0] for p in pairs}),
        "builders. Verify receipts, usage and credits manually.",
    )
print(
    "Demo: 0:00 problem and company → 0:20 run scan → 0:45 compare a cluster and sources → 1:10 show three purchased inputs and name builders → 1:45 test Editor on ASI:One → 2:10 export brief and explain the decision."
)
print(
    "Submit repo, video, addresses and credits at https://hackathons.crewbasecollective.com/ before 6 PM."
)
