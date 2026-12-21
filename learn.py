"""The Learn tab: a word, a space picture, one good article and a few moments from history.

No AI is used. Every line is the publisher's own text:
  * Word of the day: Merriam-Webster's own feed (word, meaning and example sentence).
  * Space picture: NASA's Astronomy Picture of the Day, taken from the NASA feed by news_engine.
  * Today's article and On this day: Wikipedia's free daily feed (Wikimedia).
Each part is optional: if one source cannot be read, the others still show.
"""
import datetime as dt
import json
import re
import xml.etree.ElementTree as ET

import news_config as cfg
import news_engine


def _text(node, name):
    for child in node:
        if child.tag.split("}")[-1] == name:
            return (child.text or "").strip()
    return ""


def word_of_the_day(fetch=news_engine._http_get):
    """Newest Merriam-Webster word: word, how to say it, word type, meaning and example."""
    root = ET.fromstring(fetch(cfg.WORD_FEED))
    item = root.find(".//item")
    if item is None:
        return None
    word = _text(item, "title")
    link = _text(item, "link")
    meaning = _text(item, "shortdef")
    summary = _text(item, "summary")  # itunes:summary is plain text
    say = re.search(r"\\([^\\]+)\\", summary)
    kind = re.search(r"\\[^\\]+\\\s+(noun|verb|adjective|adverb|pronoun|preposition|conjunction|interjection)", summary)
    example = ""
    for line in summary.splitlines():
        line = line.strip()
        if line.startswith("//"):
            example = line.lstrip("/ ").strip()
            break
    if not word or not link.startswith("https://www.merriam-webster.com/"):
        return None
    return {"word": word, "say": say.group(1) if say else "", "kind": kind.group(1) if kind else "",
            "meaning": meaning, "example": example, "url": link, "source": "Merriam-Webster"}


def _wiki_url(page):
    url = ((page or {}).get("content_urls") or {}).get("mobile", {}).get("page", "")
    return url if url.startswith("https://en.m.wikipedia.org/") or url.startswith("https://en.wikipedia.org/") else ""


def _short(text, limit=420):
    """Cut long text at the end of a sentence."""
    text = news_engine._clean_text(text)
    if len(text) <= limit:
        return text
    cut = text[:limit]
    end = max(cut.rfind(". "), cut.rfind("? "), cut.rfind("! "))
    return cut[:end + 1] if end > 120 else cut.rsplit(" ", 1)[0] + "…"


def wikipedia_today(local_date, fetch=news_engine._http_get):
    """Today's featured article and a few calm 'On this day' events from Wikipedia."""
    data = json.loads(fetch(cfg.WIKI_FEED.format(date=local_date.strftime("%Y/%m/%d"))))
    out = {"article": None, "on_this_day": []}
    tfa = data.get("tfa") or {}
    if tfa.get("extract") and _wiki_url(tfa):
        out["article"] = {"title": (tfa.get("titles") or {}).get("normalized") or tfa.get("title", ""),
                          "summary": _short(tfa["extract"]), "url": _wiki_url(tfa), "source": "Wikipedia"}
    events = []
    for e in data.get("onthisday") or []:
        url = _wiki_url((e.get("pages") or [None])[0])
        if e.get("text") and e.get("year") and url:
            events.append({"year": e["year"], "text": news_engine._clean_text(e["text"]), "url": url})
    calm = [e for e in events if not any(w in e["text"].lower() for w in cfg.ON_THIS_DAY_AVOID)]
    picked = (calm + [e for e in events if e not in calm])[: cfg.ON_THIS_DAY_COUNT]
    out["on_this_day"] = sorted(picked, key=lambda e: e["year"])
    return out


def build_learn(now=None, fetch=news_engine._http_get, picture=None, local_offset_hours=3):
    """Everything for the Learn tab. Never raises: a broken source just leaves its card out."""
    now = now or dt.datetime.now(dt.timezone.utc)
    local_date = (now + dt.timedelta(hours=local_offset_hours)).date()
    learn = {"word": None, "picture": picture, "article": None, "on_this_day": [], "errors": []}
    try:
        learn["word"] = word_of_the_day(fetch)
    except Exception as exc:
        learn["errors"].append(f"Word of the day: {type(exc).__name__}: {exc}"[:160])
    try:
        learn.update(wikipedia_today(local_date, fetch))
    except Exception as exc:
        learn["errors"].append(f"Wikipedia: {type(exc).__name__}: {exc}"[:160])
    return learn
