import datetime as dt
import html
import json
import re
import unittest

import gold_bill
import gold_shops
import money
import money_cards
import news_engine as ne
import news_ui

NOW = dt.datetime(2026, 12, 28, 20, tzinfo=dt.timezone.utc)


NIFTY = {"28122026": 25250, "24122026": 25000, "21122026": 25500, "27112026": 25250}


# Short copies of what each real page says.
PAGES = {
    gold_shops.GULF_NEWS: "Rates 28th Dec 2026 <b>Date</b> 24K 22K 21K 18K 28 Dec 2026 43.60 40.80 39.00 33.00 27 Dec 2026 43.70 40.90 39.10 33.10 "
                          "21 Dec 2026 45.00 42.00 40.10 34.00 27 Nov 2026 43.00 40.00 38.00 32.00",
    gold_shops.BAHRAIN_SHOPS: "<script>x</script><td>Market reference (this site)</td><td>BHD 38.98</td><td>BHD 42.53</td>"
                              "<td>Malabar Gold &amp; Diamonds <a>source</a> · 28 Dec, 6:20 pm</td><td>BHD 40.70 <i>(+4.7%)</i></td><td>BHD 43.70 (+2.8%)</td>"
                              "<td>Joyalukkas <a>source</a> · 28 Dec, 6:20 pm</td><td>BHD 41.00 (+4.7%)</td><td>BHD 43.60 (+2.5%)</td>",
    gold_shops.JOS_ALUKKAS: "Updated on: 28-12-26, 9:27:58 AM 24K Gold / gram ₹ 12,535 22K Gold / gram ₹ 11,485 18K "
                            "22 Carat Gold Rate in kerala Per Gram 28 Dec 2026 ₹ 11,485 -1.46% 27 Dec 2026 ₹ 11,655 0% 21 Dec 2026 ₹ 11,600 0%",
    gold_shops.KERALA_RATES: "Kerala gold rate today (28 Dec 2026): 22 carat (22K) gold is ₹11,485 per gram and ₹91,880 per pavan (8 g).",
    gold_shops.GROWW: "Last updated: 28 Dec 2026 The gold price in Kerala stands at ₹12,529.00 per gram for 24 karat gold (99.9% purity), "
                      "₹11,490.00 per gram for 22 karat gold",
}


def fake(spot=None, history=None, rupee=None, shares=NIFTY, pages=PAGES):
    s = {"spot_usd_oz": 3600, "price_as_of": "2026-12-28T19:00:00Z", "paxg_usd": 3580, "xaut_usd": 3585, **(spot or {})}
    h = history or [{"d": "2026-11-27", "c": 4000}, {"d": "2026-12-21", "c": 3600}, {"d": "2026-12-25", "c": 3750}]
    r = rupee or {"2026-11-27": {"INR": 92}, "2026-12-21": {"INR": 94}, "2026-12-24": {"INR": 93}, "2026-12-28": {"INR": 94}}

    def get(url):
        if url in PAGES:
            if url not in pages:
                raise OSError("404")
            return pages[url].encode()
        if "nseindia" in url:
            key = url[-12:-4]
            if key not in shares:
                raise OSError("404")
            return f"Index Name,Index Date,Closing Index Value\nNifty Next 50,x,1\nNifty 50,{key[:2]}-{key[2:4]}-{key[4:]},{shares[key]}\n".encode()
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
        bahrain, kerala = m["gold"]["bahrain"], m["gold"]["kerala"]
        self.assertEqual((bahrain["22"], bahrain["24"]), (40.80, 43.60))
        self.assertAlmostEqual(bahrain["pavan"], 326.4)
        self.assertEqual([(x["name"], x["22"]) for x in bahrain["shops"]], [("Malabar Gold", 40.7), ("Gulf News", 40.8), ("Joyalukkas", 41.0)])
        self.assertEqual(bahrain["moves"]["day"], {"pct": -0.24, "since": "2026-12-27"})
        self.assertEqual(bahrain["moves"]["month"]["pct"], 2.0)
        self.assertEqual((kerala["22"], kerala["pavan"]), (11485, 91880))
        self.assertEqual(kerala["moves"]["day"], {"pct": -1.46, "since": "2026-12-27"})
        self.assertAlmostEqual(m["gold"]["world"]["bhd"], 3600 / 31.1034768 * .376 * 22 / 24, places=3)
        self.assertEqual(m["rupee"]["inr_per_bhd"], 250.0)

    def test_kerala_price_is_never_the_dinar_price_converted(self):
        m = money.build_money(NOW, fake(pages={k: v for k, v in PAGES.items() if k in (gold_shops.GULF_NEWS, gold_shops.BAHRAIN_SHOPS)}))
        self.assertIsNone(m["gold"]["kerala"])
        self.assertNotIn("Kerala gold", news_ui.rates_html(m))
        self.assertNotIn("KERALA", money.notification_text(m))

    def test_old_or_strange_shop_prices_are_left_out(self):
        old = {**PAGES, gold_shops.GROWW: PAGES[gold_shops.GROWW].replace("28 Dec 2026", "10 Dec 2026").replace("11,490", "9,900"),
               gold_shops.GULF_NEWS: PAGES[gold_shops.GULF_NEWS].replace("40.80", "4.08")}
        m = money.build_money(NOW, fake(pages=old))
        self.assertEqual(m["gold"]["kerala"]["22"], 11485)
        self.assertEqual([x["name"] for x in m["gold"]["bahrain"]["shops"]], ["Malabar Gold", "Joyalukkas"])
        self.assertEqual(len(m["errors"]), 2)

    def test_gold_works_without_the_world_rate_when_shops_agree(self):
        for bad in ({"paxg_usd": 3000, "xaut_usd": 3000}, {"stale": True}):
            m = money.build_money(NOW, fake(spot=bad))
            self.assertIsNone(m["gold"]["world"])
            self.assertEqual(m["gold"]["bahrain"]["22"], 40.8)
            self.assertNotIn("World rate", news_ui.rates_html(m))
        one = money.build_money(NOW, fake(spot={"stale": True}, pages={gold_shops.GROWW: PAGES[gold_shops.GROWW]}))
        self.assertIsNone(one["gold"])
        self.assertNotIn("carat", news_ui.rates_html(one))

    def test_lowest_price_is_marked_only_when_prices_differ(self):
        out = news_ui.rates_html(money.build_money(NOW, fake()))
        self.assertRegex(out, r"Malabar Gold</a> <b>Lowest</b>")
        same = {**PAGES, gold_shops.GROWW: PAGES[gold_shops.GROWW].replace("11,490", "11,485")}
        out = news_ui.rates_html(money.build_money(NOW, fake(pages=same)))
        self.assertEqual(out.count("Lowest"), 1)

    def test_gold_bill_starts_with_the_shop_rates(self):
        m = money.build_money(NOW, fake())
        out = news_ui.rates_html(m)
        data = json.loads(html.unescape(re.search(r'data-gold="([^"]+)"', out)[1]))
        self.assertEqual(data, {"rates": {"bahrain": 40.8, "kerala": 11485}, "tax": {"bahrain": 10, "kerala": 3}, "dinar": 250.0})
        self.assertIn('class="bill" hidden', out)
        self.assertNotIn("Gold bill", news_ui.rates_html({**m, "gold": None}))
        self.assertIn('"kerala": null', html.unescape(gold_bill.bill_html({"bahrain": m["gold"]["bahrain"], "kerala": None}, None)))

    def test_new_date_on_yesterdays_rate_is_not_a_new_rate(self):
        """After midnight in India the site already says 29 Dec, with the rate of 28 Dec."""
        page = PAGES[gold_shops.JOS_ALUKKAS].replace("28-12-26", "29-12-26").replace("Per Gram ", "Per Gram 29 Dec 2026 ₹ 11,485 0% ")
        spot = {"price_as_of": "2026-12-29T02:00:00Z"}
        for hour, since in ((dt.datetime(2026, 12, 28, 18, 33), "2026-12-27"), (dt.datetime(2026, 12, 29, 2, 36), "2026-12-27"),
                            (dt.datetime(2026, 12, 29, 9, 0), "2026-12-28")):
            kerala = money.build_money(hour.replace(tzinfo=dt.timezone.utc), fake(spot=spot, pages={**PAGES, gold_shops.JOS_ALUKKAS: page}))["gold"]["kerala"]
            self.assertEqual(kerala["moves"]["day"]["since"], since)
            self.assertEqual(kerala["date"], "2026-12-29" if hour.hour == 9 else "2026-12-28")
        page = PAGES[gold_shops.JOS_ALUKKAS].replace("28-12-26", "29-12-26")  # new date on top, not yet in the list
        kerala = money.build_money(NOW, fake(pages={**PAGES, gold_shops.JOS_ALUKKAS: page}))["gold"]["kerala"]
        self.assertEqual((kerala["date"], kerala["moves"]["day"]["since"]), ("2026-12-28", "2026-12-27"))

    def test_shop_date_near_new_year(self):
        self.assertEqual(gold_shops._near_year("31", "Dec", dt.date(2027, 1, 1)), dt.date(2026, 12, 31))

    def test_broken_sources_leave_no_empty_box(self):
        def broken(url):
            raise OSError("down")
        m = money.build_money(NOW, broken)
        self.assertEqual(len(m["errors"]), 8)
        self.assertEqual(news_ui.rates_html(m), "")
        self.assertEqual(news_ui.rates_html(None), "")

    def test_gold_without_rupee_rate_still_shows_both_places(self):
        m = money.build_money(NOW, fake(rupee={"2026-01-01": {"INR": 90}}))
        out = news_ui.rates_html(m)
        self.assertIn("BHD 40.800", out)
        self.assertIn("₹11,485", out)
        self.assertNotIn("1 dinar in rupees", out)

    def test_nifty_skips_holidays(self):
        n = money.build_money(NOW, fake())["nifty"]
        self.assertEqual((n["value"], n["date"]), (25250, "2026-12-28"))
        self.assertEqual(n["moves"]["day"], {"pct": 1.0, "since": "2026-12-24"})
        self.assertEqual(n["moves"]["week"]["pct"], -0.98)
        early = dt.datetime(2026, 12, 28, 2, 20, tzinfo=dt.timezone.utc)
        self.assertEqual(money.nifty(early, fake(shares={"24122026": 25000, "23122026": 25100}))["date"], "2026-12-24")
        self.assertIsNone(money.build_money(NOW, fake(shares={}))["nifty"])

    def test_money_cards(self):
        days = [dt.date(2027, 1, 1) + dt.timedelta(days=i) for i in range(len(money_cards.CARDS))]
        self.assertEqual(len({money_cards.for_day(d)["title"] for d in days}), len(money_cards.CARDS))
        out = news_ui.learn_html({"money_card": money_cards.for_day(days[0])}, NOW)
        self.assertIn("Money in 1 minute", out)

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
                         "BAHRAIN GOLD 22 carat, 1 g: BHD 40.800, down 0.2%\nKERALA GOLD 22 carat, 1 g: ₹11,485, down 1.5%\n1 DINAR: ₹250.00, up 1.1%\nNIFTY 50: 25,250.00, up 1.0%\n\n")
        self.assertEqual(money.notification_text(None), "")
        self.assertEqual(money.notification_text({"gold": None, "rupee": None}), "")
