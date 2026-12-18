"""Odd Jobs VECTOR: paper-only RiverBit testnet preflight. No wallet or order API."""

import argparse
import json
import math
import re
import time
from http.client import HTTPException, HTTPSConnection

HOST = 'pre-api.riverbit.io'
INFO = f'https://{HOST}/info'
# Local paper policy, not exchange guarantees. Notional includes leverage.
LIMITS = dict(max_leverage=5, min_usdc=10, max_usdc=100, max_age_ms=10000,
              max_spread_bps=10, max_risk_pct=1)


def fetch_book(coin):
    connection = HTTPSConnection(HOST, timeout=6)
    try:
        connection.request('POST', '/info', json.dumps({'type': 'l2Book', 'coin': coin}),
                           {'Content-Type': 'application/json'})
        response = connection.getresponse()
        if response.status != 200:
            raise OSError('Market data unavailable')
        raw = response.read(65537)
        if len(raw) > 65536:
            raise ValueError('Oversized book')
        return json.loads(raw)
    finally:
        connection.close()


def positive(value):
    if isinstance(value, bool):
        raise ValueError
    number = float(value)
    if not math.isfinite(number) or not 1e-12 <= number <= 1e12:
        raise ValueError
    return number


def blocked(*reasons):
    return dict(mode='paper_only', network='RiverBit testnet', order_submitted=False,
                source=INFO, decision='BLOCK', reasons=list(reasons), limits=LIMITS.copy())


def guard(coin='BTC', side='long', notional=20, leverage=2, equity=1000, stop_pct=2):
    """Check a single hypothetical position against a fresh public book."""
    if not isinstance(coin, str) or not re.fullmatch('[A-Z0-9]{1,16}', coin) or side not in ('long', 'short'):
        return blocked('invalid_market_or_side')
    try:
        notional, leverage, equity, stop_pct = map(positive, (notional, leverage, equity, stop_pct))
    except (TypeError, ValueError, OverflowError):
        return blocked('invalid_input')
    result = blocked()
    reasons = result['reasons']
    result.update(coin=coin, side=side, notional_usdc=notional, leverage=leverage,
                  equity_usdc=equity, stop_pct=stop_pct)
    if not leverage.is_integer() or not 1 <= leverage <= LIMITS['max_leverage']:
        reasons.append('leverage_out_of_bounds')
    if not LIMITS['min_usdc'] <= notional <= LIMITS['max_usdc']:
        reasons.append('notional_out_of_bounds')
    if notional > equity * leverage:
        reasons.append('insufficient_margin')
    if stop_pct * leverage >= 100:
        reasons.append('stop_exceeds_margin')
    # Planned loss only: excludes fees, gaps, liquidation and slippage.
    result['planned_loss_usdc'] = notional * stop_pct / 100
    if notional * stop_pct > equity * LIMITS['max_risk_pct']:
        reasons.append('risk_budget_exceeded')
    if reasons:
        return result

    try:
        book = fetch_book(coin)
        if book['coin'] != coin or type(book['time']) is not int:
            raise ValueError
        age = int(time.time() * 1000) - book['time']
        if not 0 <= age <= LIMITS['max_age_ms']:
            reasons.append('stale_or_future_book')
            return result
        bids, asks = book['levels']
        bid, ask = positive(bids[0]['px']), positive(asks[0]['px'])
        bid_depth = bid * positive(bids[0]['sz'])
        ask_depth = ask * positive(asks[0]['sz'])
        if bid >= ask:
            raise ValueError
    except (OSError, HTTPException):
        reasons.append('market_unavailable')
        return result
    except (ValueError, TypeError, KeyError, IndexError, OverflowError, RecursionError):
        reasons.append('invalid_book')
        return result

    spread = 20000 * (ask - bid) / (ask + bid)
    entry = ask if side == 'long' else bid
    stop = entry * (1 + (-1 if side == 'long' else 1) * stop_pct / 100)
    result.update(book_time_ms=book['time'], bid=bid, ask=ask, spread_bps=round(spread, 4),
                  entry=entry, hypothetical_stop=stop, top_depth_usdc=min(bid_depth, ask_depth))
    if spread > LIMITS['max_spread_bps']:
        reasons.append('wide_spread')
    if min(bid_depth, ask_depth) < notional:
        reasons.append('thin_book')
    if (side == 'long' and stop >= bid) or (side == 'short' and stop <= ask):
        reasons.append('stop_inside_spread')
    if not reasons:
        result['decision'] = 'PAPER_PASS'
    return result


class Parser(argparse.ArgumentParser):
    def error(self, message):
        print(json.dumps(blocked('invalid_arguments')))
        raise SystemExit(2)


def main():
    parser = Parser(description=__doc__, allow_abbrev=False)
    parser.add_argument('--coin', type=str.upper, default='BTC')
    parser.add_argument('--side', choices=('long', 'short'), default='long')
    parser.add_argument('--notional', default=20, help='Total exposure in test USDC, including leverage')
    parser.add_argument('--leverage', default=2)
    parser.add_argument('--equity', default=1000, help='Hypothetical test USDC available')
    parser.add_argument('--stop-pct', default=2, help='Hypothetical adverse price move in percent')
    print(json.dumps(guard(**vars(parser.parse_args())), allow_nan=False))


if __name__ == '__main__':
    main()
