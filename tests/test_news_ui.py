import datetime as dt
import unittest

import news_ui

NOW = dt.datetime(2026, 11, 21, 5, 0, tzinfo=dt.timezone.utc)


def story(title, **kw):
    base = {"category": "World", "title": title, "summary": "", "url": "https://a.com/1", "lead_source": "A",
            "sources": [{"name": "A", "url": "u"}, {"name": "B", "url": "u"}], "n_sources": 2, "official": False,
            "published": (NOW - dt.timedelta(hours=2)).isoformat(), "score": 20}
    return {**base, **kw}


class UITests(unittest.TestCase):
    def test_text_from_feeds_is_escaped(self):
        d = {"sections": {"World": [story("<script>alert(1)</script> & more", summary='"><img src=x onerror=1>')]},
             "total_stories": 1, "unconfirmed_dropped": 0, "feeds_ok": 1, "feeds_total": 1}
        out = news_ui.page_html(d, NOW)
        self.assertNotIn("<script>", out)
        self.assertNotIn("<img", out)
        self.assertIn("&lt;script&gt;", out)

    def test_empty_digest_shows_guidance(self):
        d = {"sections": {}, "total_stories": 0, "unconfirmed_dropped": 0, "feeds_ok": 0, "feeds_total": 5}
        self.assertIn("No confirmed stories right now", news_ui.page_html(d, NOW))

    def test_no_indented_html_that_markdown_could_treat_as_code(self):
        d = {"sections": {"World": [story("Headline here")]}, "total_stories": 1, "unconfirmed_dropped": 0,
             "feeds_ok": 1, "feeds_total": 1}
        self.assertNotIn("\n", news_ui.page_html(d, NOW))

    def test_ago(self):
        self.assertEqual(news_ui.ago((NOW - dt.timedelta(minutes=5)).isoformat(), NOW), "5 min ago")
        self.assertEqual(news_ui.ago((NOW - dt.timedelta(hours=3)).isoformat(), NOW), "3 h ago")


if __name__ == "__main__":
    unittest.main()


class LeadTests(unittest.TestCase):
    def test_lead_prefers_wide_coverage_and_avoids_incidents(self):
        local = story("Five killed after ambulance collides with pickup truck", n_sources=2, score=50)
        wide = story("Government announces national vaccination drive", n_sources=4, score=20)
        self.assertEqual(news_ui.pick_lead([local, wide])["title"], wide["title"])

    def test_lead_falls_back_when_only_weak_stories(self):
        a = story("Local council approves budget for roads", n=2, score=30)
        self.assertEqual(news_ui.pick_lead([a])["title"], a["title"])

    def test_explainers_never_lead(self):
        e = story("Why prices change", n=1, score=99, confirmation="Explainer")
        self.assertIsNone(news_ui.pick_lead([e]))


class ReaderEnhancementTests(unittest.TestCase):
    def test_today_page_has_search_and_category_filters(self):
        d = {"sections": {"World": [story("Headline here")]}, "total_stories": 1,
             "unconfirmed_dropped": 0, "feeds_ok": 1, "feeds_total": 1}
        out = news_ui.page_html(d, NOW)
        self.assertIn('class="story-search"', out)
        self.assertIn('data-filter="World"', out)
        self.assertIn('data-category="World"', out)

    def test_archive_renders_saved_days_and_search(self):
        history = [{"date": "2026-11-20", "sections": {"World": [story("Archived headline")]}}]
        out = news_ui.archive_html(history, NOW)
        self.assertIn("Friday, 20 November 2026", out)
        self.assertIn("Archived headline", out)
        self.assertIn('class="story-search"', out)

    def test_must_know_has_clear_seven_day_label_and_search(self):
        item = story("Important headline")
        item.update({"days_seen": 2, "category": "World"})
        result = {"stories": [item], "days_covered": 5, "from": "2026-11-17", "to": "2026-11-21"}
        out = news_ui.must_know_html(result)
        self.assertIn("7-day catch-up", out)
        self.assertIn("5 saved daily editions available", out)
        self.assertIn('class="story-search"', out)

    def test_article_title_and_each_publisher_have_separate_links(self):
        item = story("Readable headline")
        item["sources"] = [
            {"name": "Publisher One", "url": "https://one.example/news"},
            {"name": "Publisher Two", "url": "https://two.example/news"},
        ]
        d = {"sections": {"World": [item]}, "total_stories": 1,
             "unconfirmed_dropped": 0, "feeds_ok": 1, "feeds_total": 1}
        out = news_ui.page_html(d, NOW)
        self.assertIn('href="https://one.example/news"', out)
        self.assertIn('href="https://two.example/news"', out)
        self.assertIn('class="source-link"', out)
        self.assertIn('class="hl" href="https://a.com/1"', out)

    def test_archive_has_quick_date_navigation(self):
        history = [
            {"date": "2026-11-19", "sections": {"World": [story("Earlier headline")]}},
            {"date": "2026-11-20", "sections": {"World": [story("Later headline")]}},
        ]
        out = news_ui.archive_html(history, NOW)
        self.assertIn('class="archive-nav"', out)
        self.assertIn('data-date-target="archive-2026-11-20"', out)
        self.assertIn('id="archive-2026-11-19"', out)
