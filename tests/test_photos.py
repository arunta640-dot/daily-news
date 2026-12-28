import datetime as dt
import unittest

import news_engine as ne
import news_ui

SRC = {"name": "X", "domains": ["x.com"]}


def feed(inner):
    return (f'<rss xmlns:media="http://search.yahoo.com/mrss/" version="2.0"><channel><item><title>T</title>'
            f'<link>https://x.com/1</link><description>Hello there.</description>{inner}</item></channel></rss>').encode()


def image(inner):
    return ne.parse_feed(feed(inner), SRC)[0]["image"]


class PhotoTests(unittest.TestCase):
    def test_reads_thumbnail_content_and_enclosure(self):
        self.assertEqual(image('<media:thumbnail width="240" url="https://i.x.com/a.jpg"/>'), "https://i.x.com/a.jpg")
        self.assertEqual(image('<media:content medium="image" url="https://i.x.com/b.jpg"/>'), "https://i.x.com/b.jpg")
        self.assertEqual(image('<enclosure type="image/jpeg" url="https://i.x.com/c.jpg"/>'), "https://i.x.com/c.jpg")

    def test_picks_the_widest_and_skips_video_and_http(self):
        self.assertEqual(image('<media:content width="140" url="https://i.x.com/s.jpg"/><media:content width="700" url="https://i.x.com/l.jpg"/>'), "https://i.x.com/l.jpg")
        self.assertEqual(image('<media:content type="video/mp4" url="https://i.x.com/v.mp4"/>'), "")
        self.assertEqual(image('<media:thumbnail url="http://i.x.com/a.jpg"/>'), "")

    def test_no_photo_leaves_no_empty_box(self):
        self.assertEqual(image(""), "")
        s = {"category": "World", "title": "T", "summary": "S.", "url": "https://x.com/1", "sources": [], "n_sources": 1,
             "official": False, "published": "2026-12-28T00:00:00+00:00", "image": ""}
        now = dt.datetime(2026, 12, 28, 5, tzinfo=dt.timezone.utc)
        self.assertNotIn("<img", news_ui.story_html(s, now))
        self.assertIn("<img", news_ui.story_html({**s, "image": "https://i.x.com/a.jpg"}, now))

    def test_missing_photo_comes_from_the_outlet_page(self):
        s = {"image": "", "sources": [{"name": "A", "url": "u1"}, {"name": "B", "url": "u2"}]}
        ne._add_missing_photos([s], lambda url, domains: ("", "https://i.x.com/p.jpg" if url == "u2" else ""))
        self.assertEqual(s["image"], "https://i.x.com/p.jpg")
