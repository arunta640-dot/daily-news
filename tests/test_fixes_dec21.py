"""Offline tests for the Dec 2026 fixes: routine RBI notices, menu-text summaries, failed-feed report."""
import datetime as dt
import unittest
from unittest.mock import patch

import news_config as cfg
import news_engine as ne
import news_history
import news_ui

NOW = dt.datetime(2026, 12, 21, 3, 0, tzinfo=dt.timezone.utc)
RBI = next(s for s in cfg.SOURCES if s["name"] == "Reserve Bank of India")


def rss(*items):
    body = "".join(f"<item><title>{t}</title><link>{l}</link><description>{d}</description>"
                   f"<pubDate>{NOW:%a, %d %b %Y %H:%M:%S +0000}</pubDate></item>" for t, l, d in items)
    return f"<rss><channel>{body}</channel></rss>".encode()


class RoutineNoticeTests(unittest.TestCase):
    ROUTINE = [
        "RBI to conduct 28-day Variable Rate Repo (VRR) auction under LAF on December 21, 2026",
        "Auction of State Government Securities",
        "Money Market Operations as on December 17, 2026",
        "Treasury Bills: Full Auction Result",
        "171 st Special SLBC Meeting for the State of Rajasthan",
        "RBI imposes monetary penalty on The Example Co-operative Bank Ltd",
    ]
    NEWS = [
        "RBI keeps repo rate unchanged at 5.25%",
        "Monetary Policy Statement, 2026-27",
        "RBI cuts repo rate by 25 basis points",
        "RBI issues new rules on digital lending to protect borrowers",
    ]

    def test_routine_titles_are_recognised(self):
        for title in self.ROUTINE:
            self.assertTrue(ne.is_routine(title, RBI), title)

    def test_policy_news_is_kept(self):
        for title in self.NEWS:
            self.assertFalse(ne.is_routine(title, RBI), title)

    def test_other_sources_are_not_filtered(self):
        self.assertFalse(ne.is_routine("Auction of State Government Securities", {"name": "BBC"}))

    def test_digest_drops_routine_rbi_notices(self):
        src = {**RBI, "url": "https://rbi.org.in/feed"}
        feed = rss(("Treasury Bills: Full Auction Result", "https://www.rbi.org.in/a?prid=1", "Results"),
                   ("RBI keeps repo rate unchanged at 5.25%", "https://www.rbi.org.in/a?prid=2", "Policy"))
        d = ne.build_digest(now=NOW, fetch=lambda url: feed, sources=[src])
        titles = [s["title"] for s in d["sections"].get("Economy", [])]
        self.assertEqual(titles, ["RBI keeps repo rate unchanged at 5.25%"])
        self.assertEqual(d["source_report"]["Reserve Bank of India [Economy]"]["routine"], 1)

    def test_must_know_drops_routine_notices_saved_earlier(self):
        def story(title, *names):
            return {"category": "Economy", "title": title, "summary": "", "url": "https://www.rbi.org.in/x",
                    "lead_source": names[0], "sources": [{"name": n, "url": "https://x"} for n in names],
                    "n_sources": len(names), "official": True, "published": NOW.isoformat(), "score": 1}
        history = [{"date": "2026-12-19", "sections": {"Economy": [
            story("Governor's Interaction with MSMEs and Banks", "Reserve Bank of India")]}},
                   {"date": "2026-12-20", "sections": {"Economy": [
            story("Treasury Bills: Full Auction Result", "Reserve Bank of India"),
            story("Governor's Interaction with MSMEs and Banks", "Reserve Bank of India"),
            story("RBI keeps repo rate unchanged at 5.25%", "Reserve Bank of India", "The Hindu Business")]}}]
        titles = [s["title"] for s in news_history.build_must_know(history)["stories"]]
        # Routine notices go; an RBI-only notice goes even after 2 days; news that outlets also
        # reported stays.
        self.assertEqual(titles, ["RBI keeps repo rate unchanged at 5.25%"])


class MenuTextTests(unittest.TestCase):
    APOD_MENU = ("APOD Science APOD APOD: 2026 December 20 –… Today’s APOD Archive Submissions Index Search "
                 "Calendar RSS Education About Discuss APOD Astronomy Picture of the Day Discover the cosmos!")

    def test_menu_text_is_detected(self):
        self.assertTrue(ne.looks_like_menu(self.APOD_MENU))

    def test_real_summaries_are_kept(self):
        for text in [
            "Dubai: More than 25,000 young men and women from across the Arab world have participated.",
            "Sheikh Mohammed bin Rashid Al Maktoum, Vice-President and Prime Minister of the UAE, said so.",
            "Two men on a motorcycle opened fire outside the office on December 15",
            "Michelle is one of hundreds of women joining legal action against Pfizer.",
        ]:
            self.assertFalse(ne.looks_like_menu(text), text)

    def test_apod_page_gives_the_explanation(self):
        page = ("<html><body><header><a>APOD</a></header><main><div><a>APOD</a> <a>Archive</a> <a>Search</a></div>"
                "<p>Discover the cosmos! Each day a different image or photograph of our fascinating universe is featured.</p>"
                "<p><b>Explanation:</b> Does the Sun always set in the same direction? No. As the months change, "
                "the direction toward the setting Sun changes, too.</p></main></body></html>")
        parser = ne._ArticleTextParser()
        parser.feed(page)
        self.assertTrue(ne._best_excerpt(parser).startswith("Does the Sun always set in the same direction?"))

    def test_menu_block_is_skipped_on_other_pages(self):
        page = ("<main><div>Home World India Sport Business Science Video Live</div>"
                "<p>The city council approved a new bus route that will run every ten minutes from January.</p></main>")
        parser = ne._ArticleTextParser()
        parser.feed(page)
        self.assertTrue(ne._best_excerpt(parser).startswith("The city council approved"))

    def test_menu_summary_from_feed_is_replaced_by_the_page_text(self):
        nasa = {"name": "NASA", "url": "https://nasa.gov/feed", "domains": ("nasa.gov",),
                "category": "Science", "tier": "official"}
        feed = rss(("APOD: 2026 December 20 – Solstice: A Year of Sunsets", "https://science.nasa.gov/apod-1",
                    self.APOD_MENU))
        page = ("Does the Sun always set in the same direction? No.", "https://science.nasa.gov/sunset.jpg")
        with patch.object(ne, "_article_page", return_value=page) as fetched:
            d = ne.build_digest(now=NOW, fetch=lambda url: feed, sources=[nasa])
        fetched.assert_called_once()
        # The picture goes to the Learn tab, not the Science list.
        self.assertNotIn("Science", d["sections"])
        self.assertEqual(d["picture"]["title"], "Solstice: A Year of Sunsets")
        self.assertEqual(d["picture"]["summary"], page[0])
        self.assertEqual(d["picture"]["image"], page[1])

    def test_picture_of_the_day_is_not_the_top_story(self):
        apod = {"category": "Science", "title": "APOD: 2026 December 20 – Solstice", "official": True,
                "n_sources": 1, "score": 50, "confirmation": "Official source"}
        news = {"category": "World", "title": "Largest prisoner exchange of the war begins", "official": False,
                "n_sources": 3, "score": 30, "confirmation": "Reported by 3 outlets"}
        self.assertIs(news_ui.pick_lead([apod, news]), news)


class FailedFeedTests(unittest.TestCase):
    def test_failed_feeds_are_listed_on_the_page(self):
        ok = {"name": "A", "url": "https://a.com/feed", "domains": ("a.com",), "category": "World", "tier": "major"}
        bad = {"name": "B", "url": "https://b.com/feed", "domains": ("b.com",), "category": "World", "tier": "major"}

        def fetch(url):
            if url == bad["url"]:
                raise OSError("HTTP Error 404: Not Found")
            return rss(("Floods hit region", "https://a.com/1", "d"))
        d = ne.build_digest(now=NOW, fetch=fetch, sources=[ok, bad])
        self.assertEqual(d["feeds_ok"], 1)
        self.assertEqual([f["name"] for f in d["feeds_failed"]], ["B [World]"])
        page = news_ui.page_html(d, now=NOW)
        self.assertIn("1 source couldn't be read today", page)
        self.assertIn("HTTP Error 404", page)


if __name__ == "__main__":
    unittest.main()
