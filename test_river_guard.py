import json
import subprocess
import sys
import unittest
from unittest.mock import patch

import river_guard as rg


def book(bid='100', ask='100.05', size='2', stamp=99999, coin='BTC'):
    return {'coin': coin, 'time': stamp,
            'levels': [[{'px': px, 'sz': size}] for px in (bid, ask)]}


@patch('river_guard.time.time', return_value=100)
class GuardTests(unittest.TestCase):
    def test_public_request_only(self, clock):
        with patch.object(rg, 'HTTPSConnection') as client:
            conn = client.return_value
            response = conn.getresponse.return_value
            response.status = 200
            response.read.return_value = json.dumps(book()).encode()
            result = rg.guard()
            client.assert_called_once_with('pre-api.riverbit.io', timeout=6)
            conn.request.assert_called_once_with('POST', '/info',
                json.dumps({'type': 'l2Book', 'coin': 'BTC'}), {'Content-Type': 'application/json'})
            conn.close.assert_called_once()
            self.assertEqual(result['decision'], 'PAPER_PASS')
            self.assertFalse(result['order_submitted'])
            self.assertAlmostEqual(result['hypothetical_stop'], 100.05 * .98)

    def test_short_at_limits(self, clock):
        with patch.object(rg, 'fetch_book', return_value=book()):
            result = rg.guard(side='short', notional=100, leverage=5, equity=200)
            self.assertEqual(result['decision'], 'PAPER_PASS')
            self.assertEqual(result['hypothetical_stop'], 102)

    def test_local_blocks_before_network(self, clock):
        with patch.object(rg, 'fetch_book') as fetch:
            for args in [dict(leverage=6), dict(leverage=1.5), dict(notional=101),
                         dict(notional=9), dict(stop_pct=0), dict(equity=1),
                         dict(equity=30), dict(coin='../'), dict(side='buy'),
                         dict(stop_pct=50), dict(notional='NaN'), dict(equity='inf')]:
                with self.subTest(args=args):
                    result = rg.guard(**args)
                    self.assertEqual(result['decision'], 'BLOCK')
                    self.assertTrue(result['reasons'])
                    json.dumps(result, allow_nan=False)
            fetch.assert_not_called()

    def test_book_blocks(self, clock):
        for data, reason in [(book(ask='101'), 'wide_spread'), (book(size='.01'), 'thin_book'),
                             (book(stamp=89999), 'stale_or_future_book'),
                             (book(stamp=100001), 'stale_or_future_book'),
                             (book(coin='XRP'), 'invalid_book'), (book(ask='99'), 'invalid_book'),
                             (book(size='nan'), 'invalid_book'), ({}, 'invalid_book')]:
            with self.subTest(data=data), patch.object(rg, 'fetch_book', return_value=data):
                result = rg.guard()
                self.assertEqual(result['decision'], 'BLOCK')
                self.assertIn(reason, result['reasons'])

    def test_stop_inside_spread(self, clock):
        with patch.object(rg, 'fetch_book', return_value=book()):
            self.assertIn('stop_inside_spread', rg.guard(stop_pct=.01)['reasons'])

    def test_timeout(self, clock):
        with patch.object(rg, 'fetch_book', side_effect=TimeoutError('private detail')):
            result = rg.guard()
            self.assertEqual(result['reasons'], ['market_unavailable'])
            self.assertNotIn('private detail', json.dumps(result))

    def test_cli_json(self, clock):
        for arg in ['nan', '10']:
            text = subprocess.check_output([sys.executable, '-B', rg.__file__, '--leverage', arg])
            self.assertEqual(json.loads(text)['decision'], 'BLOCK')


if __name__ == '__main__':
    unittest.main()
