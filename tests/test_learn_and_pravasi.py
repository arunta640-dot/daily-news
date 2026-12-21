"""Offline tests for the Learn tab, the Pravasi corner and the Kerala section."""
import datetime as dt
import json
import unittest

import build_site
import learn
import news_config as cfg
import news_engine as ne
import news_ui

NOW = dt.datetime(2026, 12, 21, 3, 0, tzinfo=dt.timezone.utc)

WORD_FEED = """<rss xmlns:itunes="http://www.itunes.com/dtds/podcast-1.0.dtd"
 xmlns:mw="https://www.merriam-webster.com/word-of-the-day"><channel><item>
<title>repartee</title><link>https://www.merriam-webster.com/word-of-the-day/repartee-2026-12-20</link>
<itunes:summary>Merriam-Webster's Word of the Day for December 20, 2026 is: repartee  \\rep-er-TEE\\ noun
Repartee can refer to a conversation in which clever statements and replies are made quickly.

// The twins' repartee at the back of the class always cracked up their classmates.

Examples: more text</itunes:summary>
<mw:shortdef>an exchange of clever statements and replies</mw:shortdef>
</item></channel></rss>"""

WIKI = {
    "tfa": {"titles": {"normalized": "Handover of Macau"}, "extract": "Macau was handed over to China in 1999. " * 3,
            "content_urls": {"mobile": {"page": "https://en.m.wikipedia.org/wiki/Handover_of_Macau"}}},
    "onthisday": [
        {"year": 2004, "text": "A bomb attack killed many people.", "pages": [
            {"content_urls": {"mobile": {"page": "https://en.m.wikipedia.org/wiki/A"}}}]},
        {"year": 1999, "text": "Portugal handed Macau to China.", "pages": [
            {"content_urls": {"mobile": {"page": "https://en.m.wikipedia.org/wiki/B"}}}]},
        {"year": 1803, "text": "The Louisiana Purchase was completed.", "pages": [
            {"content_urls": {"mobile": {"page": "https://en.m.wikipedia.org/wiki/C"}}}]},
        {"year": 1957, "text": "A ship was launched.", "pages": [
            {"content_urls": {"mobile": {"page": "https://evil.example/x"}}}]},
    ],
}


def fake_fetch(url):
    if url == cfg.WORD_FEED:
        return WORD_FEED.encode()
    if url.startswith("https://api.wikimedia.org/"):
        return json.dumps(WIKI).encode()
    raise OSError("offline")


def rss(*items):
    body = "".join(f"<item><title>{t}</title><link>{l}</link><description>{d}</description>"
                   f"<pubDate>{NOW:%a, %d %b %Y %H:%M:%S +0000}</pubDate></item>" for t, l, d in items)
    return f"<rss><channel>{body}</channel></rss>".encode()


class LearnTests(unittest.TestCase):
    def test_word_of_the_day_uses_the_dictionary_text(self):
        w = learn.word_of_the_day(fake_fetch)
        self.assertEqual(w["word"], "repartee")
        self.assertEqual(w["say"], "rep-er-TEE")
        self.assertEqual(w["kind"], "noun")
        self.assertEqual(w["meaning"], "an exchange of clever statements and replies")
        self.assertTrue(w["example"].startswith("The twins' repartee"))

    def test_wikipedia_today_prefers_calm_events_and_safe_links(self):
        out = learn.wikipedia_today(dt.date(2026, 12, 21), fake_fetch)
        self.assertEqual(out["article"]["title"], "Handover of Macau")
        years = [e["year"] for e in out["on_this_day"]]
        self.assertEqual(years, [1803, 1999, 2004])  # the calm ones first, oldest at the top
        self.assertNotIn("https://evil.example/x", [e["url"] for e in out["on_this_day"]])

    def test_a_broken_source_does_not_break_the_tab(self):
        out = learn.build_learn(now=NOW, fetch=lambda url: (_ for _ in ()).throw(OSError("down")))
        self.assertIsNone(out["word"])
        self.assertEqual(len(out["errors"]), 2)
        self.assertIn("Nothing to learn yet today", news_ui.learn_html(out, NOW))

    def test_learn_tab_shows_every_card(self):
        out = learn.build_learn(now=NOW, fetch=fake_fetch,
                                picture={"title": "Solstice", "url": "https://science.nasa.gov/x",
                                         "summary": "Does the Sun set in the same place?",
                                         "image": "https://assets.science.nasa.gov/a.jpg", "source": "NASA"})
        page = news_ui.learn_html(out, NOW)
        for text in ("Word of the day", "repartee", "Space picture of the day", "Learn one thing today",
                     "Handover of Macau", "On this day", "Louisiana Purchase", 'loading="lazy"'):
            self.assertIn(text, page)
        self.assertNotIn("\n", page)

    def test_picture_address_must_be_https(self):
        self.assertEqual(news_ui._picture("javascript:alert(1)", "x"), "")


class PravasiAndKeralaTests(unittest.TestCase):
    def item(self, title, summary="", category="Gulf"):
        return {"title": title, "summary": summary, "category": category}

    def test_pravasi_needs_a_gulf_place_and_a_pravasi_topic(self):
        self.assertTrue(ne.is_pravasi(self.item("Bahrain changes work permit fees for expats")))
        self.assertTrue(ne.is_pravasi(self.item("NORKA opens new help desk", category="Kerala")))
        self.assertFalse(ne.is_pravasi(self.item("Saudi Arabia wins football match")))
        self.assertFalse(ne.is_pravasi(self.item("Visa rules change in Canada", category="World")))
        self.assertFalse(ne.is_pravasi(self.item("UAE expat health study", category="Health")))
        # "nri" must be a word on its own, not part of another word
        self.assertFalse(ne.is_pravasi(self.item("Henrik leaves club", category="World")))

    def test_pravasi_stories_get_their_own_section(self):
        gulf = {"name": "G", "url": "https://g.com/feed", "domains": ("g.com",), "category": "Gulf", "tier": "major"}
        kerala = {"name": "K", "url": "https://k.com/feed", "domains": ("k.com",), "category": "Kerala", "tier": "major"}
        feeds = {gulf["url"]: rss(("Kuwait to deport expats who break residency rules", "https://g.com/1", "Officials said."),
                                  ("Dubai opens new metro line", "https://g.com/2", "The line opens today.")),
                 kerala["url"]: rss(("Kochi Water Metro adds services", "https://k.com/1", "More boats run."))}
        d = ne.build_digest(now=NOW, fetch=lambda url: feeds[url], sources=[gulf, kerala])
        self.assertEqual([s["title"] for s in d["sections"]["Pravasi"]],
                         ["Kuwait to deport expats who break residency rules"])
        self.assertEqual([s["title"] for s in d["sections"]["Gulf"]], ["Dubai opens new metro line"])
        self.assertEqual([s["title"] for s in d["sections"]["Kerala"]], ["Kochi Water Metro adds services"])
        self.assertEqual(list(d["sections"])[:2], ["Pravasi", "Kerala"])

    def test_kerala_feeds_are_configured(self):
        names = {s["name"] for s in cfg.SOURCES if s["category"] == "Kerala"}
        self.assertEqual(names, {"The Hindu Kerala", "New Indian Express Kerala"})


class SiteTests(unittest.TestCase):
    def test_site_has_four_tabs(self):
        story = {"category": "World", "title": "Sample", "summary": "s", "url": "https://a.com/1",
                 "lead_source": "A", "sources": [{"name": "A", "url": "https://a.com/1"}], "n_sources": 2,
                 "official": False, "published": NOW.isoformat(), "score": 1}
        digest = {"generated_at": NOW.isoformat(), "sections": {"World": [story]}, "total_stories": 1,
                  "unconfirmed_dropped": 0, "feeds_ok": 1, "feeds_total": 1,
                  "learn": learn.build_learn(now=NOW, fetch=fake_fetch)}
        must = {"from": "2026-12-21", "to": "2026-12-21", "days_covered": 1, "stories": []}
        page = build_site.render(digest, must, [])
        for tab in ('data-t="must"', 'data-t="today"', 'data-t="learn"', 'data-t="archive"'):
            self.assertIn(tab, page)
        self.assertIn("repartee", page)

    def test_word_of_the_day_leads_the_notification(self):
        digest = {"sections": {"World": [{"title": "Big news"}]},
                  "learn": {"word": {"word": "repartee", "meaning": "clever replies"}}}
        self.assertTrue(ne.to_notification(digest).startswith("WORD OF THE DAY: repartee (clever replies)"))


if __name__ == "__main__":
    unittest.main()


class LiveCheckFixesTests(unittest.TestCase):
    """Things seen on the live page on 21 Dec 2026."""

    def test_unicode_ellipsis_placeholder_is_not_a_summary(self):
        raw = (b"<rss><channel><item><title>Bahrain bank launches training</title>"
               b"<link>https://www.bizbahrain.com/a/</link><description>[\xe2\x80\xa6]</description>"
               b"<pubDate>Mon, 21 Dec 2026 02:00:00 +0000</pubDate></item></channel></rss>")
        self.assertEqual(ne.parse_feed(raw, {})[0]["summary"], "")

    def test_gulf_news_sport_and_paid_posts_stay_out(self):
        gn = next(s for s in cfg.SOURCES if s["name"] == "Gulf News")
        feed = rss(("Il Forno outlines dining options across UAE branches",
                    "https://gulfnews.com/friday/friday-partner/il-forno-1.5", "Menu."),
                   ("Klaasen makes admission after Gulf Giants loss", "https://gulfnews.com/sport/cricket/k-1.5", "Dubai: x."),
                   ("UAE sets new traffic rules for 2027", "https://gulfnews.com/uae/transport/rules-1.5", "Dubai: x."))
        d = ne.build_digest(now=NOW, fetch=lambda url: feed, sources=[{**gn, "url": "https://gulfnews.com/f"}])
        titles = [s["title"] for stories in d["sections"].values() for s in stories]
        self.assertEqual(titles, ["UAE sets new traffic rules for 2027"])

    def test_visa_news_for_gulf_citizens_abroad_is_not_pravasi(self):
        self.assertFalse(ne.is_pravasi({"title": "Saudi citizens exempt from entry visa requirements for Serbia",
                                        "summary": "", "category": "Gulf"}))
        self.assertTrue(ne.is_pravasi({"title": "UAE changes visit visa rules for families of expats",
                                       "summary": "", "category": "Gulf"}))
