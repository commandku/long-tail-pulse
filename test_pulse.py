import json
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

import pulse


def pool(name, mint, liq, vol, change=10.0, buys=60, sells=40):
    return {"data": [{
        "attributes": {
            "name": f"{name} / SOL", "address": "pool" + mint,
            "base_token_price_usd": "1", "fdv_usd": "1000",
            "reserve_in_usd": str(liq),
            "volume_usd": {"h24": str(vol)},
            "price_change_percentage": {"h1": "1", "h24": str(change)},
            "transactions": {"h24": {"buys": buys, "sells": sells, "unique_traders": 5}},
            "pool_created_at": "2026-12-12T00:00:00Z",
        },
        "relationships": {
            "base_token": {"data": {"id": "solana_" + mint}},
            "dex": {"data": {"id": "raydium"}},
        },
    }]}


class PulseTest(unittest.TestCase):
    def load(self, docs):
        paths = []
        for doc in docs:
            f = tempfile.NamedTemporaryFile("w", suffix=".json", delete=False)
            json.dump(doc, f); f.close(); paths.append(f.name)
        return pulse.load_pools(paths)

    def test_dedupe_keeps_deepest_pool(self):
        pools = self.load([pool("AAA", "mint1", 100, 500), pool("AAA", "mint1", 900, 500)])
        self.assertEqual(len(pools), 1)
        self.assertEqual(pools[0]["liquidity_usd"], 900)

    def test_mood_and_concentration(self):
        pools = self.load([
            pool("AAA", "m1", 1000, 700), pool("BBB", "m2", 1000, 200),
            pool("CCC", "m3", 1000, 100),
        ])
        stats, by_vol, movers, hottest, fresh = pulse.build(
            pools, datetime(2026, 12, 12, tzinfo=timezone.utc))
        self.assertEqual(stats["mood"], "buyers in control")
        self.assertAlmostEqual(stats["top3_volume_share"], 1.0)
        self.assertEqual(by_vol[0]["name"], "AAA")

    def test_thread_posts_fit_and_thin_ice_named(self):
        pools = self.load([pool("HOT", "m9", 10, 5000)])
        stats, by_vol, movers, hottest, fresh = pulse.build(
            pools, datetime(2026, 12, 12, tzinfo=timezone.utc))
        for post in pulse.share_text(stats, by_vol, hottest).split("\n\n"):
            self.assertLessEqual(len(post), 280)
        self.assertIn("thin ice", pulse.report_text(stats, by_vol, movers, hottest, fresh))


if __name__ == "__main__":
    unittest.main()
