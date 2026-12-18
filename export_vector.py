"""Export a self-contained, historical VECTOR session for the screening site."""

import json
import os
from datetime import datetime
from pathlib import Path
import httpx
from river_guard import guard
from bearcase import BEARCASE, OUTPUT

root = Path(__file__).parent
site = root / ".northstar/screening"
s = httpx.get("http://127.0.0.1:8077/state").raise_for_status().json()
if (
    s.get("error")
    or not s.get("scores")
    or not s["pools"]
    or not all(s["evidence"].values())
):
    raise SystemExit("Wait for a complete snapshot")
for pool in s["pools"]:
    if pool["paused"] or pool["q"]:
        raise SystemExit("Export a fresh paper session only")
s["forecast"] = {
    k: v for k, v in s["forecast"].items() if k not in ("returns", "weights")
}
# Recheck a rounded Coinbase threshold through the acquired marketplace verifier.
threshold = int(s["prices"][-1] // 1000) * 1000
claim = f"Bitcoin is currently trading above ${threshold:,} today."
try:
    fact = (
        httpx.post(
            "https://pactdesk.elementalearn.com/api/v1/factpulse",
            json={"claim": claim},
            timeout=8,
        )
        .raise_for_status()
        .json()
    )
    checked = datetime.fromisoformat(fact["checked_at_utc"]).timestamp()
    if abs(checked - s["at"]) > 360 or fact["verdict"] not in (
        "VERIFIED",
        "CONTRADICTED",
        "UNVERIFIED",
    ):
        raise ValueError("stale or invalid verdict")
    s["evidence"]["factpulse"] = [
        dict(
            at=checked,
            text=f"{claim} {fact['verdict']} · {fact['summary'][:320]} Same Coinbase underlying; not an independent exchange.",
            url="https://pactdesk.elementalearn.com/#direct-workbench",
        )
    ]
except (httpx.HTTPError, ValueError, TypeError, KeyError):
    s["warnings"].append("FactPulse verification unavailable")
if OUTPUT.exists():
    record = json.loads(OUTPUT.read_text())
    if record["agent"] == BEARCASE and record["source"] == "chat_protocol":
        s["evidence"]["bearcase"] = [
            dict(
                at=datetime.fromisoformat(record["saved_at"]).timestamp(),
                text=record["prompt"] + " · " + record["response"][:1200],
                url="https://asi1.ai/ai/" + BEARCASE,
            )
        ]
side = "long" if s["forecast"]["probability"] > 0.5 else "short"
check = guard(side=side)
if "spread_bps" in check:
    s["evidence"]["river"] = [
        dict(
            at=check["book_time_ms"] / 1000,
            text=f"{check['decision']} · BTC {side} scenario · 20 test USDC at 2×. Spread {check['spread_bps']} bps vs 10 bps limit. {'; '.join(check['reasons'])} No order sent.",
            url="https://github.com/lopkiloinm/winterhack/blob/master/river_guard.py",
        )
    ]
sample = json.loads((root / "skills/oddjobs-1024/sample.json").read_text())
s["evidence"]["exchange"] = [
    dict(
        at=datetime.fromisoformat(sample["as_of"]).timestamp(),
        text=f"Recorded BTC-USDC mark {sample['mark_usdc']:,.2f} USDC · {sample['spread_bps']} bps spread. {sample['downside_24h'][2]['hits']} of {sample['pairs_24h']} overlapping daily returns fell at least 3%. View the skill and snapshot.",
        url="https://github.com/lopkiloinm/winterhack/tree/master/skills/oddjobs-1024",
    )
]
# Opt in to a single AIsa review on export; no keys or client calls in the replay.
if os.getenv("VECTOR_REVIEW") == "1":
    key = os.getenv("AISA_API_KEY") or next(
        line.split("=", 1)[1].strip().strip("\"'")
        for line in (root / ".env").read_text().splitlines()
        if line.startswith("AISA_API_KEY=")
    )
    summary = dict(
        returns_pct=s["trend"],
        forecast=s["forecast"],
        windows=len(s["prices"]) - 25,
        downside=s["insurance"],
        venue_gaps=[p["gap"] for p in s["pools"]],
    )
    result = (
        httpx.post(
            "https://api.aisa.one/v1/chat/completions",
            headers={"Authorization": "Bearer " + key},
            timeout=25,
            json={
                "model": "gpt-4.1-mini",
                "max_tokens": 180,
                "messages": [
                    {
                        "role": "system",
                        "content": "Audit this simulated BTC desk. In at most 60 words, flag the most material statistical weakness using a supplied number, and suggest a specific validation test. Historical 24h windows overlap. No trade advice. Plain text.",
                    },
                    {"role": "user", "content": json.dumps(summary)},
                ],
            },
        )
        .raise_for_status()
        .json()
    )
    review = result["choices"][0]["message"]["content"].strip()
    if not review or key in review:
        raise ValueError("Invalid AIsa response")
    s["evidence"]["review"] = [dict(at=s["at"], text=review, url="https://aisa.one/")]
page = (root / "vector.html").read_text()
page = page.replace(
    'const s = await (await fetch("/state")).json();', "const s = snapshot;"
).replace("Date.now() / 1000 - s.at > 330", "false")
page = (
    page.replace(
        "5 MIN CYCLE / 3 LOCAL FETCH AGENTS", "HISTORICAL REPLAY / REFRESH TO RESET"
    )
    .replace(
        "Every five minutes the maker", "In the local app, every five minutes the maker"
    )
    .replace(
        "Session positions and fees carry forward until server restart.",
        "This replay resets on reload.",
    )
)
page = page.replace(
    "<main>",
    '<main><p><a href="/">← Odd Jobs</a> · Recorded agent outputs, not live quotes. Try Buy 25, then Sell 25 to compare fees and LP outcomes. <a href="https://github.com/lopkiloinm/winterhack/blob/master/vector_lab.py">Live engine source</a></p>',
)
start = page.index("    async function fill(")
end = page.index("    function poll()", start)
page = (
    page[:start]
    + """    async function fill(at, index, size) {
      const r = snapshot.pools[index];
      if (Math.abs(r.q+size)>500) { $('tx').textContent='Position limit: 500'; return; }
      const cost = q => r.b * Math.log(1-r.prior+r.prior*Math.exp(q/r.b));
      const paid = cost(r.q+size)-cost(r.q), fee = Math.abs(paid)*.015;
      r.cash += paid+fee; r.fees += fee; r.q += size;
      r.price = 1/(1+(1-r.prior)/r.prior*Math.exp(-r.q/r.b));
      await update();
      $('tx').textContent = 'Replay fill · average price '+pct(paid/size);
    }
"""
    + page[end:]
)
page = page.replace(
    "    poll();\n    setInterval(poll, 5000);",
    "    const snapshot = "
    + json.dumps(s, allow_nan=False).replace("<", "\\u003c")
    + ";\n    poll();",
)
assert "fetch(" not in page and "const snapshot =" in page
(site / "vector.html").write_text(page)
