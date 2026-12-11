import tempfile
import unittest
from pathlib import Path

from oddsscout.core import Contest, EnteredLedger, filter_contests, rank_contests


def c(name, fee=0, pool=100, places=1, participants=100, days=5):
    return Contest(name, fee, pool, places, participants, days)


class TestCore(unittest.TestCase):
    def test_win_probability(self):
        self.assertAlmostEqual(c("a", places=3, participants=1200).win_probability, 0.0025)

    def test_rank_by_odds_then_ev(self):
        ranked = rank_contests([c("low", places=1, participants=1000),
                                 c("high", places=5, participants=80)])
        self.assertEqual([x.name for x in ranked], ["high", "low"])

    def test_filter_paid_expired_entered(self):
        contests = [c("free"), c("paid", fee=10), c("old", days=-1), c("done")]
        kept, dropped = filter_contests(contests, entered_names={"done"})
        self.assertEqual([x.name for x in kept], ["free"])
        self.assertEqual(len(dropped), 3)

    def test_ledger_dedup_persists(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "entered.json"
            ledger = EnteredLedger(path)
            self.assertTrue(ledger.mark_entered("Winter Meme Sprint"))
            self.assertFalse(ledger.mark_entered("winter meme sprint"))
            self.assertEqual(EnteredLedger(path).names, {"Winter Meme Sprint"})


if __name__ == "__main__":
    unittest.main()
