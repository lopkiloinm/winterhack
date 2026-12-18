"""Export a self-contained, historical VECTOR session for the screening site."""

import json
from pathlib import Path
import httpx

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
