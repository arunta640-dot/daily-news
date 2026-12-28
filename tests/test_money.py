import datetime as dt
import json
import unittest

import money
import news_engine as ne
import news_ui

NOW = dt.datetime(2026, 12, 28, 20, tzinfo=dt.timezone.utc)


def fake(spot=None, history=None, rupee=None):
    s = {"spot_usd_oz": 3600, "price_as_of": "2026-12-28T19:00:00Z", "paxg_usd": 3580, "xaut_usd": 3585, **(spot or {})}
    h = history or [{"d": "2026-11-27", "c": 4000}, {"d": "2026-12-21", "c": 3600}, {"d": "2026-12-25", "c": 3750}]
    r = rupee or {"2026-11-27": {"INR": 92}, "2026-12-21": {"INR": 94}, "2026-12-24": {"INR": 93}, "2026-12-28": {"INR": 94}}

    def get(url):
        if "spot" in url:
            return json.dumps(s).encode()
        if "history" in url:
            return json.dumps({"points": h}).encode()
        return json.dumps({"rates": r}).encode()
    return get


class MoneyTests(unittest.TestCase):
    def test_prices_and_changes(self):
        m = money.build_money(NOW, fake())
        self.assertEqual(m["errors"], [])
        self.assertAlmostEqual(m["gold"]["bhd"]["24"], 3600 / 31.1034768 * .376, places=3)
        self.assertAlmostEqual(m["gold"]["bhd"]["pavan"], m["gold"]["bhd"]["22"] * 8, delta=.005)
        self.assertEqual(m["gold"]["inr"]["24"], round(3600 / 31.1034768 * 94))
        self.assertEqual(m["gold"]["moves"]["day"], {"pct": -4.0, "since": "2026-12-25"})
        self.assertEqual(m["gold"]["moves"]["month"]["pct"], -10.0)
        self.assertEqual(m["rupee"]["inr_per_bhd"], 250.0)

    def test_unconfirmed_or_old_gold_is_not_shown(self):
        for bad in ({"paxg_usd": 3000, "xaut_usd": 3000}, {"paxg_usd": None, "xaut_usd": None}, {"stale": True},
                    {"price_as_of": "2026-12-20T00:00:00Z"}):
            m = money.build_money(NOW, fake(spot=bad))
            self.assertIsNone(m["gold"])
            self.assertIsNotNone(m["rupee"])
            self.assertNotIn("carat", news_ui.rates_html(m))

    def test_broken_sources_leave_no_empty_box(self):
        def broken(url):
            raise OSError("down")
        m = money.build_money(NOW, broken)
        self.assertEqual(len(m["errors"]), 2)
        self.assertEqual(news_ui.rates_html(m), "")
        self.assertEqual(news_ui.rates_html(None), "")

    def test_gold_without_rupee_shows_dinar_only(self):
        m = money.build_money(NOW, fake(rupee={"2026-01-01": {"INR": 90}}))
        out = news_ui.rates_html(m)
        self.assertIn("BHD", out)
        self.assertNotIn("₹", out)

    def test_words_and_indian_commas(self):
        self.assertEqual([news_ui._indian(n) for n in (950, 9891, 79132, 1234567)], ["950", "9,891", "79,132", "12,34,567"])
        self.assertEqual(news_ui._move({"pct": -1.3, "since": "2026-12-25"}), "Down 1.3% since 25 Dec")
        self.assertEqual(news_ui._move({"pct": 0.01, "since": "2026-12-25"}), "Same as 25 Dec")

    def test_forecasts_and_tips_are_dropped(self):
        src = {"skip_titles": "MONEY_FORECASTS"}
        for bad in ("Gold price outlook for 2027", "Should you buy gold now?", "Will gold cross 5,000?", "Gold to hit new high, say experts"):
            self.assertTrue(ne.is_routine(bad, src), bad)
        for good in ("Gold drops as investors track impact of rising West Asia tensions", "Upbeat dollar drags rupee to one-month low of 93.49"):
            self.assertFalse(ne.is_routine(good, src), good)

    def test_notification_starts_with_the_rates(self):
        self.assertEqual(money.notification_text(money.build_money(NOW, fake())),
                         "GOLD 22 carat, 1 g: BHD 39.893, down 4.0%\n1 DINAR: ₹250.00, up 1.1%\n\n")
        self.assertEqual(money.notification_text(None), "")
        self.assertEqual(money.notification_text({"gold": None, "rupee": None}), "")
