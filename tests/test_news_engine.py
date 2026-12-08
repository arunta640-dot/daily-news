"""Offline tests for the Daily News engine; no network access is used."""
import datetime as dt
import unittest
from unittest.mock import patch

import news_engine as ne

NOW = dt.datetime(2026, 11, 21, 6, 0, tzinfo=dt.timezone.utc)


def rss(*items):
    body = "".join(
        f"<item><title>{t}</title><link>{l}</link><description>{d}</description>"
        f"<pubDate>{p}</pubDate></item>" for t, l, d, p in items)
    return f"<rss><channel>{body}</channel></rss>".encode()


def when(hours_ago):
    return (NOW - dt.timedelta(hours=hours_ago)).strftime("%a, %d %b %Y %H:%M:%S +0000")


def src(name, domain, cat="World", tier="major", **kw):
    return {"name": name, "url": f"https://{domain}/feed", "domains": (domain,),
            "category": cat, "tier": tier, **kw}


def digest(feeds, sources):
    return ne.build_digest(now=NOW, fetch=lambda url: feeds[url], sources=sources)


class EngineTests(unittest.TestCase):
    def test_story_needs_two_outlets_unless_relaxed(self):
        a, b = src("A", "a.com"), src("B", "b.com")
        feeds = {
            a["url"]: rss(("Floods hit northern region, thousands evacuated", "https://a.com/1", "d", when(2)),
                          ("Lone rumour about minister resigning today", "https://a.com/2", "d", when(2))),
            b["url"]: rss(("Thousands evacuated as floods hit northern region", "https://b.com/9", "d", when(3))),
        }
        d = digest(feeds, [a, b])
        titles = [s["title"] for s in d["sections"]["World"]]
        self.assertEqual(len(titles), 1)
        self.assertIn("floods", titles[0].lower())
        self.assertEqual(d["sections"]["World"][0]["n_sources"], 2)
        self.assertEqual(d["unconfirmed_dropped"], 1)

    def test_headline_token_chains_do_not_merge_distinct_stories(self):
        base = NOW
        def item(title, tokens, domain):
            return {"category": "World", "title": title, "tokens": set(tokens),
                    "published": base, "source": domain, "outlet": domain, "tier": "major"}
        a = item("alpha bravo charlie delta", {"alpha", "bravo", "charlie", "delta"}, "a.com")
        b = item("alpha bravo charlie echo", {"alpha", "bravo", "charlie", "echo"}, "b.com")
        c = item("bravo charlie echo foxtrot", {"bravo", "charlie", "echo", "foxtrot"}, "c.com")
        groups = ne.group_stories([a, b, c])
        self.assertEqual(len(groups), 2)
        self.assertEqual(len(groups[0]["items"]), 2)
        self.assertEqual(groups[1]["items"], [c])

    def test_same_outlet_two_feeds_counts_once(self):
        a1, a2 = src("A World", "a.com"), src("A Also", "a.com")
        item = ("Government announces new road safety law nationwide", "https://a.com/x", "d", when(1))
        d = digest({a1["url"]: rss(item), a2["url"]: rss(item)}, [a1, a2])
        self.assertEqual(d["total_stories"], 0)

    def test_official_source_passes_alone(self):
        pib = src("PIB", "pib.gov.in", "India", "official")
        feeds = {pib["url"]: rss(("Cabinet approves new rail corridor project", "https://pib.gov.in/1", "d", when(4)))}
        d = digest(feeds, [pib])
        self.assertEqual(d["sections"]["India"][0]["confirmation"], "Official source")

    def test_relaxed_category_allows_single_source(self):
        h = src("Health desk", "h.com", "Health")
        feeds = {h["url"]: rss(("New vaccine guidance published for adults", "https://h.com/1", "d", when(5)))}
        self.assertEqual(digest(feeds, [h])["total_stories"], 1)

    def test_off_domain_links_are_rejected(self):
        a = src("A", "a.com", "Health")
        feeds = {a["url"]: rss(("Hospital opens new wing for children", "https://evil.example/redirect?u=a.com", "d", when(1)))}
        d = digest(feeds, [a])
        self.assertEqual(d["total_stories"], 0)
        self.assertEqual(d["source_report"]["A [Health]"]["off_domain"], 1)

    def test_stale_and_undated_dropped(self):
        a = src("A", "a.com", "Health")
        feeds = {a["url"]: rss(("Old health story from two days ago", "https://a.com/1", "d", when(60)),
                               ("Undated health story with no timestamp", "https://a.com/2", "d", ""))}
        d = digest(feeds, [a])
        self.assertEqual(d["total_stories"], 0)
        self.assertEqual(d["source_report"]["A [Health]"]["stale_or_undated"], 2)

    def test_unwanted_topics_filtered(self):
        a = src("A", "a.com", "Health")
        feeds = {a["url"]: rss(
            ("Celebrity wedding photos go viral", "https://a.com/1", "d", when(1)),
            ("Top stock picks: multibagger shares to buy", "https://a.com/2", "d", when(1)),
            ("Weekly horoscope for all signs", "https://a.com/3", "d", when(1)),
            ("Why this opinion piece matters", "https://a.com/opinion/4", "d", when(1)),
            ("Clinic network expands rural screening programme", "https://a.com/5", "d", when(1)))}
        d = digest(feeds, [a])
        self.assertEqual([s["title"] for s in d["sections"]["Health"]],
                         ["Clinic network expands rural screening programme"])
        self.assertEqual(d["source_report"]["A [Health]"]["unwanted"], 4)

    def test_keyword_scoped_feed(self):
        g = src("Gulf feed", "a.com", "Bahrain", keywords=("bahrain", "gulf"))
        feeds = {g["url"]: rss(("Bahrain opens new causeway lane", "https://a.com/1", "d", when(1)),
                               ("Parliament debates budget in Europe", "https://a.com/2", "d", when(1)))}
        d = digest(feeds, [g])
        self.assertEqual(d["total_stories"], 1)

    def test_bahrain_local_and_general_gulf_are_separate_sections(self):
        b = src("Biz Bahrain", "bizbahrain.com", "Bahrain", "regional",
                keywords=("bahrain", "manama"))
        g = src("Gulf News", "gulfnews.com", "Gulf", "major",
                keywords=("bahrain", "saudi", "uae"))
        feeds = {
            b["url"]: rss(("Manama announces new public transport service", "https://bizbahrain.com/1", "Bahrain local", when(1))),
            g["url"]: rss(("Saudi Arabia announces new tourism project", "https://gulfnews.com/1", "Saudi regional", when(2))),
        }
        d = digest(feeds, [b, g])
        self.assertIn("Bahrain", d["sections"])
        self.assertIn("Gulf", d["sections"])
        self.assertEqual(d["sections"]["Bahrain"][0]["title"], "Manama announces new public transport service")
        self.assertEqual(d["sections"]["Gulf"][0]["title"], "Saudi Arabia announces new tourism project")

    def test_arabic_script_stories_are_filtered_from_english_reader(self):
        a = src("Bahrain source", "bna.bh", "Bahrain", "official")
        feeds = {a["url"]: rss(
            ("البحرين تطلق مبادرة جديدة", "https://bna.bh/ar/1", "خبر محلي", when(1)),
            ("Bahrain launches a new public initiative", "https://bna.bh/en/2", "A new local initiative", when(2)),
            ("Manama announces new public transport plan", "https://bna.bh/en/3", "خبر محلي", when(3)),
        )}
        d = digest(feeds, [a])
        self.assertEqual([s["title"] for s in d["sections"]["Bahrain"]],
                         ["Bahrain launches a new public initiative",
                          "Manama announces new public transport plan"])
        self.assertEqual(d["sections"]["Bahrain"][1]["summary"], "")
        self.assertEqual(d["source_report"]["Bahrain source [Bahrain]"]["language_filtered"], 1)
        self.assertTrue(ne._contains_arabic("البحرين"))
        self.assertFalse(ne._contains_arabic("Bahrain"))
        self.assertTrue(ne._contains_arabic("English text مع نص عربي"))


    def test_broken_feed_does_not_stop_others(self):
        a, b = src("A", "a.com", "Health"), src("B", "b.com", "Science")
        def fetch(url):
            if url == a["url"]:
                raise TimeoutError("timed out")
            return rss(("Telescope spots distant galaxy cluster", "https://b.com/1", "d", when(2)))
        d = ne.build_digest(now=NOW, fetch=fetch, sources=[a, b])
        self.assertEqual(d["feeds_ok"], 1)
        self.assertEqual(d["total_stories"], 1)
        self.assertIn("TimeoutError", d["source_report"]["A [Health]"]["error"])

    def test_article_page_excerpt_used_when_rss_summary_missing(self):
        class Response:
            def __enter__(self): return self
            def __exit__(self, *args): return False
            def geturl(self): return "https://bizbahrain.com/story"
            def read(self, limit):
                return (b'<html><head><meta name="description" content="Officials announced a new community programme in Manama to support local residents."></head>'
                        b'<body><article><p>Full article text.</p></article></body></html>')
        with patch("news_engine.urllib.request.urlopen", return_value=Response()):
            summary = ne._article_summary("https://bizbahrain.com/story", ("bizbahrain.com",))
        self.assertIn("community programme in Manama", summary)

    def test_article_excerpt_rejects_arabic_and_off_domain_redirects(self):
        class Response:
            def __enter__(self): return self
            def __exit__(self, *args): return False
            def geturl(self): return "https://other.example/story"
            def read(self, limit): return b"<html><article><p>Some article content that is long enough to be used.</p></article></html>"
        with patch("news_engine.urllib.request.urlopen", return_value=Response()):
            summary = ne._article_summary("https://bizbahrain.com/story", ("bizbahrain.com",))
        self.assertEqual(summary, "")

    def test_html_wrapped_placeholder_summary_is_removed(self):
        a = src("Biz Bahrain", "bizbahrain.com", "Bahrain", "regional")
        xml = ("""<rss><channel><item>
            <title>Manama announces new community programme</title>
            <link>https://bizbahrain.com/story</link>
            <description><![CDATA[<p>[...]</p>]]></description>
            <pubDate>Sat, 21 Nov 2026 05:00:00 +0000</pubDate>
            </item></channel></rss>""").encode()
        entries = ne.parse_feed(xml, a)
        self.assertEqual(entries[0]["summary"], "")

    def test_rss_content_encoded_fills_placeholder_description(self):
        a = src("Biz Bahrain", "bizbahrain.com", "Bahrain", "regional")
        xml = ("""<rss xmlns:content="http://purl.org/rss/1.0/modules/content/"><channel><item>
            <title>Manama launches new community programme</title>
            <link>https://bizbahrain.com/story</link>
            <description>[...]</description>
            <content:encoded><![CDATA[<p>Officials announced a new community programme in Manama to support local residents.</p>]]></content:encoded>
            <pubDate>Sat, 21 Nov 2026 05:00:00 +0000</pubDate>
            </item></channel></rss>""").encode()
        entries = ne.parse_feed(xml, a)
        self.assertEqual(entries[0]["summary"],
                         "Officials announced a new community programme in Manama to support local residents.")

    def test_atom_feed_and_text_output(self):
        a = src("A", "a.com", "Health")
        atom = ("<feed xmlns='http://www.w3.org/2005/Atom'><entry><title>Atom health item here today</title>"
                "<link href='https://a.com/atom1'/><summary>&lt;p&gt;Short&lt;/p&gt;</summary>"
                f"<updated>{(NOW - dt.timedelta(hours=1)).isoformat()}</updated></entry></feed>").encode()
        d = digest({a["url"]: atom}, [a])
        self.assertEqual(d["sections"]["Health"][0]["summary"], "Short")
        text = ne.to_text(d)
        self.assertIn("Atom health item here today", text)
        self.assertIn("Sources working: 1/1", text)


if __name__ == "__main__":
    unittest.main()
