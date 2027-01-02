import os, sys, unittest, datetime as D
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import analyze as an, pull


def synth(edge, n_days=300, seed=1):
    """Six exclusive strikes per city-day. The true distribution sharpens the quoted one by `edge`."""
    rng = np.random.default_rng(seed); rows, out = [], {}
    for i in range(n_days):
        d = str(D.date(2026, 6, 1) + D.timedelta(days=i))
        for c in range(15):
            q = rng.dirichlet(np.ones(6)); p = q ** edge; p /= p.sum(); win = rng.choice(6, p=p)
            for k in range(6):
                t = f"KXHIGH{c}-{i}-{k}"; b = np.floor(q[k] * 100) / 100
                rows.append({"ticker": t, "series": f"KXHIGH{c}", "date": d, "bid": f"{b:.2f}", "ask": f"{b + .01:.2f}"})
                out[t] = "yes" if k == win else "no"
    return rows, out


class T(unittest.TestCase):
    def test_no_edge_is_killed(self):
        r = an.analyse(*synth(1.0)); self.assertEqual(r["verdict"], "KILL"); self.assertEqual(r["events_without_exactly_one_yes"], 0)

    def test_big_edge_passes(self):
        self.assertEqual(an.analyse(*synth(1.6))["verdict"], "PASS")

    def test_recent_loss_kills(self):
        rows, out = synth(1.6); r2, o2 = synth(0.5, seed=2)
        rows = [r for r in rows if r["date"] <= an.SPLIT] + [r for r in r2 if r["date"] > an.SPLIT]
        o = {r["ticker"]: (out if r["date"] <= an.SPLIT else o2)[r["ticker"]] for r in rows}
        self.assertTrue(an.analyse(rows, o)["kills"]["K2_recent_part_not_positive"])

    def test_pnl_by_hand(self):
        b, a = np.array([.10]), np.array([.12])
        self.assertAlmostEqual(an.pnl(np.array([-1]), b, a, np.array([0.]))[0], .10 - .07 * .9 * .1)
        self.assertAlmostEqual(an.pnl(np.array([-1]), b, a, np.array([1.]))[0], .10 - 1 - .07 * .9 * .1)
        self.assertAlmostEqual(an.pnl(np.array([1]), b, a, np.array([1.]))[0], 1 - .12 - .07 * .12 * .88)

    def test_one_sided_never_trades(self):
        self.assertFalse(an.decide(np.array([0., .97]), np.array([.05, 1.])).any())

    def test_quote_never_uses_the_future(self):
        k = lambda t, b: {"end_period_ts": t, "yes_bid": {"close": b}, "yes_ask": {"close_dollars": "0.5"}}
        self.assertEqual(pull.quote([k(100, "0.1"), k(200, "0.2"), k(300, "0.3")], 250), ("0.2", "0.5", 200))
        self.assertIsNone(pull.quote([k(300, "0.3")], 250))

    def test_target(self):
        d = D.date(2026, 7, 4)
        self.assertEqual(pull.snapshot_target(["2026-07-05T06:00:00Z", "2026-07-04T20:00:00Z"], d), pull.ts("2026-07-04T06:00:00Z"))
        self.assertIsNone(pull.snapshot_target(["2026-07-04T20:00:00Z"], d))

    def test_spent_period_is_excluded(self):
        self.assertFalse(pull.wanted(D.date(2026, 7, 1)) or pull.wanted(D.date(2026, 11, 1)) or pull.wanted(D.date(2025, 6, 30)))
        self.assertTrue(pull.wanted(D.date(2026, 6, 30)) and pull.wanted(D.date(2026, 11, 2)))

    def test_odd_ticker(self):
        self.assertIsNone(pull.obs_date("KXHIGHX-2-T5")); self.assertFalse(pull.wanted(None))

    def test_check_gate(self):
        rows, _ = synth(1.0, 310)
        self.assertTrue(an.coverage(rows)["gate_ok"])
        self.assertFalse(an.coverage(rows[:12000])["gate_ok"])
        for r in rows[:3000]: r["bid"] = None
        self.assertFalse(an.coverage(rows)["gate_ok"])


if __name__ == "__main__":
    unittest.main()
