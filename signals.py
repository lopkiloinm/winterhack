import asyncio
import re
import time
import xml.etree.ElementTree as ET
from datetime import UTC, datetime
from email.utils import parsedate_to_datetime
from urllib.parse import urlsplit

import httpx

RULES = [
    (
        "Pricing",
        r"prices?|pricing|cheaper|discounts?|subscription|fees?",
        "Sales",
        "Compare the published tiers with your next renewal quote before changing discounts.",
    ),
    (
        "Reliability",
        r"outage|breach|lawsuit|sues|downtime|recall|banned",
        "Operations",
        "Check the original incident or filing and review exposure before briefing customers.",
    ),
    (
        "Capital",
        r"raises?|raised|funding|acqui\w+|merger|valuation|invests?",
        "Strategy",
        "Verify the deal status and identify which customer segment the funds could target.",
    ),
    (
        "Distribution",
        r"partner\w*|integrat\w+|teams up|deal",
        "Partnerships",
        "Check which accounts use the named channel and test the onboarding path.",
    ),
    (
        "Product",
        r"launch\w*|unveil\w*|release\w*|introduc\w*|announc\w*|rolls out|debuts?",
        "Product",
        "Confirm availability, then benchmark the new offering against your most requested workflow.",
    ),
    (
        "Hiring",
        r"hiring|layoffs?|jobs|recruit\w*",
        "Strategy",
        "Check current job openings for a shift in team or regional investment.",
    ),
]
DEFAULT = (
    "Watch",
    "",
    "Research",
    "Verify the original source before changing the roadmap.",
)


def topic(text):
    text = re.sub(
        r"^(?:watch|track|monitor|brief me on|research|rank|scan)\s+",
        "",
        text.strip(),
        flags=re.IGNORECASE,
    )
    text = re.sub(r"\s+for me$", "", text.rstrip(" .?!"), flags=re.IGNORECASE)
    if not re.fullmatch(r"[\w &.+-]{1,64}", text) or not any(c.isalnum() for c in text):
        raise ValueError("Enter a company or product name, e.g. Anthropic.")
    return text


def item(title, source, url, stamp):
    if not url.startswith(("https://", "http://")) or not urlsplit(url).hostname:
        return None
    return {
        "title": title.strip()[:300],
        "source": source[:100],
        "url": url,
        "stamp": int(stamp),
    }


async def news(client, query, since):
    response = await client.get(
        "https://news.google.com/rss/search",
        params={"q": f'"{query}" when:7d', "hl": "en-US", "gl": "US", "ceid": "US:en"},
    )
    response.raise_for_status()
    rows = []
    for node in ET.fromstring(response.content).iter("item"):
        source = node.findtext("source") or "Google News"
        title = node.findtext("title", "").removesuffix(" - " + source)
        stamp = parsedate_to_datetime(node.findtext("pubDate")).timestamp()
        rows.append(item(title, source, node.findtext("link", ""), stamp))
    return rows


async def hacker(client, query, since):
    response = await client.get(
        "https://hn.algolia.com/api/v1/search_by_date",
        params={
            "query": query,
            "tags": "story",
            "hitsPerPage": 60,
            "numericFilters": f"created_at_i>{since}",
        },
    )
    response.raise_for_status()
    return [
        item(
            h["title"] or "",
            "Hacker News",
            "https://news.ycombinator.com/item?id=" + h["objectID"],
            h["created_at_i"],
        )
        for h in response.json()["hits"]
    ]


async def collect(query):
    now = int(time.time())
    since = now - 7 * 86400
    async with httpx.AsyncClient(timeout=6, follow_redirects=True) as client:
        results = await asyncio.gather(
            news(client, query, since),
            hacker(client, query, since),
            return_exceptions=True,
        )
    rows, feeds = [], {}
    for name, result in zip(["Google News", "Hacker News"], results):
        if isinstance(result, Exception):
            feeds[name] = "Unavailable: " + type(result).__name__
            continue
        matches = [
            r
            for r in result
            if r
            and since <= r["stamp"] <= now
            and re.search(
                r"(?<!\w)" + re.escape(query) + r"(?!\w)", r["title"], re.IGNORECASE
            )
        ]
        feeds[name] = len(matches)
        rows.extend(matches)
    return {"feeds": feeds, "rows": sorted(rows, key=lambda x: -x["stamp"])}


def rank(rows):
    groups = []
    for row in sorted(rows, key=lambda x: -x["stamp"]):
        words = set(re.findall(r"\w+", row["title"].casefold())) - {
            "a",
            "an",
            "the",
            "of",
            "to",
            "on",
            "and",
            "in",
        }
        for g in groups:
            if (
                row["url"] == g["url"]
                or len(words & g["words"]) / max(1, len(words | g["words"])) >= 0.65
            ):
                g["coverage"].append(row)
                break
        else:
            groups.append(dict(row, words=words, coverage=[row]))
    for g in groups:
        del g["words"]
        category, _, owner, action = next(
            (
                r
                for r in RULES
                if re.search(r"\b(?:" + r[1] + r")\b", g["title"], re.IGNORECASE)
            ),
            DEFAULT,
        )
        sources = len({r["source"].casefold() for r in g["coverage"]})
        freshness = max(0, min(35, 35 - int((time.time() - g["stamp"]) / 17280)))
        relevance = 35 if category != "Watch" else 0
        spread = min(30, (sources - 1) * 10)
        g.update(
            category=category,
            owner=owner,
            action=action,
            score=freshness + relevance + spread,
            reason=f"{freshness} recency + {relevance} event + {spread} additional outlets",
        )
    return sorted(groups, key=lambda g: -g["score"])


def brief(query, groups):
    lines = [
        f"{query} / 7-day watch",
        "Headline signals, not verified facts. Priority is not confidence.",
    ]
    seen = set()
    for i, g in enumerate(groups[:5], 1):
        day = datetime.fromtimestamp(g["stamp"], UTC).date()
        lines.append(
            f"{i}. [{g['category']} · {g['score']}/100] {g['title']}\n{g['source']} · {day} UTC · {g['url']}"
        )
        if len(seen) < 3 and g["category"] not in seen:
            seen.add(g["category"])
            lines.append(f"→ {g['owner']}: {g['action']}")
    if not groups:
        lines.append("No matching headlines. Check feed status or try a shorter name.")
    return "\n\n".join(lines)
