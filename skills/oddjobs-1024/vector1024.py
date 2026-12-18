"""Read-only Odd Jobs VECTOR BTC risk snapshot. Python 3.10+, standard library."""

import argparse
from datetime import datetime, timezone
import http.client
import json
import math
import sys
import time

HOST = 'api-testnet-stable.1024ex.com'
MARKET = 'BTC-USDC'
ROOT = f'/api/v1/perp/markets/{MARKET}/'
HOUR = 3_600_000


def fetch():
    # Direct TLS only. No cookies, environment credentials, redirects or writes.
    conn = http.client.HTTPSConnection(HOST, timeout=10)
    try:
        results = []
        for route in ('ticker', 'klines?interval=1h&limit=300'):
            conn.request('GET', ROOT + route, headers={'Accept': 'application/json'})
            response = conn.getresponse()
            if response.status != 200:
                raise ValueError(f'testnet HTTP {response.status}')
            payload = json.loads(response.read(1_000_000))
            if payload['success'] is not True:
                raise ValueError('testnet rejected request')
            results.append(payload)
        return results
    finally:
        conn.close()


def price(raw):
    value = float(raw)
    if isinstance(raw, bool) or not math.isfinite(value) or value <= 0:
        raise ValueError('invalid BTC price')
    return value


def utc(ms):
    return datetime.fromtimestamp(ms / 1000, timezone.utc).isoformat()


def snapshot(ticker, candles, now_ms):
    stamps = [r['meta']['timestamp'] for r in (ticker, candles)]
    if any(type(t) is not int or abs(now_ms - t) > 120_000 for t in stamps):
        raise ValueError('stale or invalid exchange timestamp')
    quote = ticker['data']
    if quote['market'] != MARKET:
        raise ValueError('unexpected instrument')
    mark, bid, ask = map(price, (quote['markPrice'], quote['bid'], quote['ask']))
    if ask < bid:
        raise ValueError('crossed quote')

    cutoff = min(stamps + [now_ms]) // HOUR * HOUR
    closes = {}
    sources = set()
    for bar in candles['data']:
        end = bar['closeTime']
        if end > cutoff or bar.get('isFinal') is False:
            continue
        if type(end) is not int or end % HOUR or end - bar['openTime'] != HOUR or end in closes:
            raise ValueError('misaligned or duplicate candle')
        closes[end] = price(bar['close'])
        sources.add('coinbase' if bar.get('source') == 'coinbase' else 'other/unknown')
    if cutoff not in closes:
        raise ValueError('missing latest completed hour')
    # Exact timestamp joins: gaps must not turn 25-hour moves into 24-hour moves.
    moves = [closes[t] / closes[t - 24 * HOUR] - 1 for t in sorted(closes)
             if t - 24 * HOUR in closes]
    n = len(moves)
    if n < 48:
        raise ValueError('insufficient 24h pairs')
    rows = []
    for drop in (1, 2, 3, 5, 8):
        hits = sum(round(r, 12) <= -drop / 100 for r in moves)
        # VECTOR cover() with neutral evidence, one pseudo-hit and one pseudo-miss.
        p = (hits + 1) / (n + 2)
        rows.append(dict(drop_pct=drop, hits=hits, probability=round(p, 6),
                         expected_loss=round(1000 * p, 2), paper_premium=round(1150 * p + 2, 2)))
    return dict(agent='Odd Jobs VECTOR', mode='public-testnet-read-only',
                source=f'https://{HOST}{ROOT}', market=MARKET, as_of=utc(stamps[0]),
                mark_usdc=mark, bid=bid, ask=ask, spread_bps=round(20000 * (ask - bid) / (ask + bid), 3),
                candle_sources=sorted(sources), first_close=utc(min(closes)), last_close=utc(cutoff),
                completed_hours=len(closes), missing_hours=(cutoff - min(closes)) // HOUR + 1 - len(closes),
                pairs_24h=n, up_frequency=round(sum(r > 0 for r in moves) / n, 6),
                paper_payout=1000, downside_24h=rows)


def main():
    argparse.ArgumentParser(description=__doc__).parse_args()
    try:
        result = snapshot(*fetch(), time.time_ns() // 1_000_000)
        print(json.dumps(result, indent=2, allow_nan=False))
    except (OSError, http.client.HTTPException, ValueError, TypeError, KeyError, OverflowError) as exc:
        print(f'Testnet snapshot unavailable ({type(exc).__name__}); check network, clock and data.', file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
