import json
import unittest
from unittest.mock import patch

import vector1024 as v


class SnapshotTests(unittest.TestCase):
    def setUp(self):
        self.now = 100 * v.HOUR + 1000
        self.ticker = {'meta': {'timestamp': self.now}, 'data': {
            'market': 'BTC-USDC', 'bid': 99, 'ask': 101, 'markPrice': 100}}
        self.bars = {'meta': {'timestamp': self.now}, 'data': [
            dict(openTime=(h - 1) * v.HOUR, closeTime=h * v.HOUR,
                 close=100 if h < 100 else 96, source='coinbase') for h in range(1, 102)]}

    def run_snapshot(self):
        return v.snapshot(self.ticker, self.bars, self.now)

    def test_closed_only_and_neutral_cover(self):
        self.bars['data'].reverse()
        result = self.run_snapshot()
        self.assertEqual(result['pairs_24h'], 76)
        self.assertEqual(result['spread_bps'], 200)
        self.assertEqual([r['hits'] for r in result['downside_24h']], [1, 1, 1, 0, 0])
        self.assertEqual(result['downside_24h'][2]['paper_premium'], round(1150 * 2 / 78 + 2, 2))

    def test_gap_discards_both_endpoint_pairs(self):
        del self.bars['data'][49]
        result = self.run_snapshot()
        self.assertEqual(result['pairs_24h'], 74)
        self.assertEqual(result['missing_hours'], 1)

    def test_reject_stale(self):
        self.ticker['meta']['timestamp'] -= v.HOUR
        with self.assertRaises(ValueError):
            self.run_snapshot()

    def test_reject_bad_quote(self):
        for key, value in [('bid', 102), ('market', 'BTC-USDT'), ('ask', 'NaN')]:
            with patch.dict(self.ticker['data'], {key: value}), self.assertRaises(ValueError):
                self.run_snapshot()

    def test_reject_unfinalized_latest(self):
        self.bars['data'][-2]['isFinal'] = False
        with self.assertRaises(ValueError):
            self.run_snapshot()

    @patch('vector1024.http.client.HTTPSConnection')
    def test_only_two_public_gets(self, connection):
        conn = connection.return_value
        response = conn.getresponse.return_value
        response.status = 200
        response.read.return_value = json.dumps({'success': True})
        v.fetch()
        connection.assert_called_once_with('api-testnet-stable.1024ex.com', timeout=10)
        self.assertEqual([call.args for call in conn.request.call_args_list], [
            ('GET', '/api/v1/perp/markets/BTC-USDC/ticker'),
            ('GET', '/api/v1/perp/markets/BTC-USDC/klines?interval=1h&limit=300')])
        response.status = 302
        with self.assertRaises(ValueError):
            v.fetch()
        self.assertEqual(conn.request.call_count, 3)
