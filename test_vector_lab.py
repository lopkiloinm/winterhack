import unittest
from vector_lab import allocate, cover, forecast, match, rebalance, trade


def books():
    return allocate(
        [
            dict(ticker="A", quotes=[[0.21, 0.23], [0.22, 0.24]]),
            dict(ticker="B", quotes=[[0.6, 0.7], [0.7, 0.8]]),
        ]
    )


class VectorTests(unittest.TestCase):
    def test_tail_ladder(self):
        data = dict(prices=[100 + i % 10 for i in range(180)], scores=None)
        base = forecast(data)
        self.assertAlmostEqual(base["probability"], base["base"])
        tilted = forecast(dict(data, scores={"up": 0, "tail": 1}))
        self.assertLess(tilted["probability"], base["probability"])
        self.assertAlmostEqual(sum(tilted["weights"]), 1)
        premiums = [x["premium"] for x in cover(tilted)]
        self.assertEqual(premiums, sorted(premiums, reverse=True))

    def test_roundtrip(self):
        b = books()[0]
        buy = trade(b, 0, 25)
        sell = trade(b, 25, -25)
        self.assertGreater(buy["price"], b["prior"])
        self.assertAlmostEqual(buy["paid"] + sell["paid"], 0)
        self.assertGreater(sell["fee"], 0)

    def test_budget(self):
        self.assertAlmostEqual(sum(b["budget"] for b in books()), 1000)
        for b in books():
            for size in (-100000, 100000):
                self.assertLessEqual(
                    max(size, 0) - trade(b, 0, size)["paid"], b["budget"] + 1e-8
                )

    def test_orphan_reserve(self):
        first = rebalance([], books())
        first[0].update(q=100, cash=20, fees=0.3)
        fresh = rebalance(
            first, allocate([dict(ticker="B", quotes=[[0.4, 0.44], [0.43, 0.45]])])
        )
        self.assertTrue(fresh[0]["paused"])
        self.assertEqual(fresh[0]["reserve"], 80)
        self.assertAlmostEqual(fresh[1]["budget"], 920)
        self.assertEqual(rebalance(fresh, books())[0]["q"], 100)

    def test_pairing(self):
        t = "2027-01-01T00:00:00Z"
        k = dict(
            markets=[
                dict(
                    ticker="A",
                    floor_strike=99.99,
                    strike_type="greater",
                    close_time=t,
                    yes_bid_dollars=".4",
                    yes_ask_dollars=".45",
                )
            ]
        )
        p = [
            dict(
                slug="bitcoin-above-on-test",
                markets=[
                    dict(
                        groupItemTitle="100",
                        endDate=t,
                        acceptingOrders=True,
                        bestBid=0.44,
                        bestAsk=0.46,
                    )
                ],
            )
        ]
        self.assertEqual(len(match(k, p, 1798760000)), 1)
        p[0]["markets"][0]["endDate"] = "2027-01-01T00:01:00Z"
        self.assertFalse(match(k, p, 1798760000))
