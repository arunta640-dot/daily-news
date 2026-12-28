"""Daily News engine: everyday news for a citizen, from a whitelist of genuine sources.

Pipeline:  fetch feeds -> keep only whitelisted domains and fresh items -> drop unwanted
topics -> group the same story across outlets -> require enough independent outlets ->
rank -> short digest per category.

No AI is used. Headlines and summaries are shown exactly as the outlet published them.
Standard library only (plus nothing else), so it runs anywhere, including GitHub Actions.
"""
import datetime as dt
import email.utils
import html
from html.parser import HTMLParser
import re
import urllib.parse
import urllib.error
import urllib.request
import time
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor

import news_config as cfg

UA = "Mozilla/5.0 (compatible; DailyNewsReader/1.1; personal RSS reader; +https://github.com/arunta640-dot/daily-news)"
_STOP = set("""a an the and or but of in on at to for from by with as is are was were be been it its this that
these those after before over under into than then up down out about new says say said will would could
may might has have had not no more most their his her they them he she we you i our your amid""".split())
_TAG = re.compile(r"<[^>]+>")
_WS = re.compile(r"\s+")


# ----------------------------------------------------------------------------- fetching
def _http_get(url, timeout=12, tries=2):
    """Download a feed. A second try is made after a short pause, because news sites
    sometimes drop one request (timeouts, 5xx) and work again a moment later."""
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/rss+xml, application/xml, text/xml, */*"})
    for attempt in range(tries):
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return resp.read()
        except urllib.error.HTTPError as exc:
            if exc.code < 500 or attempt == tries - 1:  # 403/404 will not fix itself in 2 seconds
                raise
        except (urllib.error.URLError, TimeoutError, OSError):
            if attempt == tries - 1:
                raise
        time.sleep(2)


def _clean_text(value):
    return _WS.sub(" ", html.unescape(_TAG.sub(" ", value or ""))).strip()


_BLOCK_TAGS = ("p", "div", "li", "ul", "ol", "section", "h1", "h2", "h3", "h4", "h5", "h6",
               "br", "figcaption", "table", "tr", "td", "blockquote")


class _ArticleTextParser(HTMLParser):
    """Extract likely article text and metadata without executing page content."""
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.meta = []
        self.image = ""
        self.parts = []
        self.blocks = [[]]  # text split at block elements, so menus and paragraphs stay apart
        self._skip = 0
        self._capture = 0

    def _new_block(self):
        if self.blocks[-1]:
            self.blocks.append([])

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag in ("script", "style", "noscript", "nav", "footer", "header", "aside"):
            self._skip += 1
        if tag == "meta":
            key = (attrs.get("name") or attrs.get("property") or "").lower()
            if key in ("description", "og:description", "twitter:description"):
                value = _clean_text(attrs.get("content", ""))
                if value:
                    self.meta.append(value)
            if key == "og:image" and not self.image:
                self.image = (attrs.get("content") or "").strip()
        if tag in ("article", "main"):
            self._capture += 1
        if tag == "p" and self._capture and not self._skip:
            self.parts.append(" ")
        if tag in _BLOCK_TAGS:
            self._new_block()

    def handle_endtag(self, tag):
        if tag in ("script", "style", "noscript", "nav", "footer", "header", "aside"):
            self._skip = max(0, self._skip - 1)
        if tag in ("article", "main"):
            self._capture = max(0, self._capture - 1)
        if tag == "p" and self._capture and not self._skip:
            self.parts.append(" ")
        if tag in _BLOCK_TAGS:
            self._new_block()

    def handle_data(self, data):
        if not self._skip and data.strip() and self._capture:
            self.parts.append(data.strip())
            self.blocks[-1].append(data.strip())

    def paragraphs(self):
        return [_clean_text(" ".join(b)) for b in self.blocks if b]


def _best_excerpt(parser):
    """Pick a real sentence from the page, never its menu."""
    paragraphs = parser.paragraphs()
    # NASA's Astronomy Picture of the Day puts the real text after "Explanation:".
    for para in paragraphs:
        if para.lower().startswith("explanation:"):
            return para.split(":", 1)[1].strip()
    # The page's own description (meta tag) first, as before; then the first real paragraph.
    for meta in parser.meta:
        clean = _clean_text(meta)
        if len(clean) >= 45 and not looks_like_menu(clean) and not _contains_arabic(clean):
            return clean
    for para in paragraphs:
        if (len(para) >= 60 and _SENTENCE_END.search(para) and not looks_like_menu(para)
                and not _contains_arabic(para)):
            return para
    return ""


def _article_summary(url, domains):
    """Get a short English excerpt from the publisher page when its RSS summary is empty."""
    return _article_page(url, domains)[0]


def _article_page(url, domains):
    """(excerpt, picture address) from the publisher's own page; ("", "") when it cannot be read."""
    if not _host_allowed(url, domains):
        return "", ""
    try:
        req = urllib.request.Request(url, headers={
            "User-Agent": UA, "Accept": "text/html,application/xhtml+xml"
        })
        with urllib.request.urlopen(req, timeout=8) as response:
            final_url = response.geturl()
            if not _host_allowed(final_url, domains):
                return "", ""
            raw = response.read(512 * 1024)
        parser = _ArticleTextParser()
        parser.feed(raw.decode("utf-8", errors="replace"))
        image = parser.image if parser.image.startswith("https://") else ""
        return _best_excerpt(parser)[:300], image
    except Exception:
        pass
    return "", ""


def _parse_date(value):
    if not value:
        return None
    value = value.strip()
    try:
        parsed = email.utils.parsedate_to_datetime(value)
    except (TypeError, ValueError, IndexError, OverflowError):
        parsed = None
    if parsed is None:
        try:
            parsed = dt.datetime.fromisoformat(value.replace("Z", "+00:00"))
        except ValueError:
            return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=dt.timezone.utc)
    return parsed.astimezone(dt.timezone.utc)


_IMG_TAG = re.compile(r"""<img\b[^>]*?\bsrc\s*=\s*["']([^"']+)["']""", re.I)


def _feed_image(node, texts):
    """The story's own photo from the feed: a media/enclosure tag first, then an image inside the text."""
    best, best_width = "", -1
    for child in node.iter():
        tag = child.tag.split("}")[-1].lower()
        url = html.unescape((child.get("url") or "").strip())
        kind = f"{child.get('type') or ''} {child.get('medium') or ''}".lower()
        is_photo = (tag == "thumbnail" or (tag == "content" and "}" in child.tag and url
                    and ("image" in kind or not kind.strip()))
                    or (tag == "enclosure" and "image" in kind))
        if not is_photo or not url.startswith("https://"):
            continue
        width = int(child.get("width")) if (child.get("width") or "").isdigit() else 0
        if width > best_width:
            best, best_width = url, width
    if best:
        return best
    for text in texts:
        for url in _IMG_TAG.findall(html.unescape(text or "")):
            if url.startswith("https://") and not re.search(r"pixel|tracker|1x1|\.gif|feedburner", url, re.I):
                return url
    return ""


def _add_missing_photos(stories, read_page=None):
    """Ask the outlets' own pages for a photo when the feed had none. Never stops the digest."""
    read_page = read_page or _article_page
    domains = {s["name"]: s["domains"] for s in cfg.SOURCES}

    def one(story):
        for src in story["sources"][:2]:
            image = read_page(src["url"], domains.get(src["name"], []))[1]
            if image:
                return image
        return ""
    todo = [s for s in stories if not s.get("image")]
    with ThreadPoolExecutor(max_workers=8) as pool:
        for story, image in zip(todo, pool.map(one, todo)):
            story["image"] = image


def parse_feed(raw, source):
    """Return raw entries (title, url, summary, published) from an RSS 2.0, RDF or Atom document."""
    root = ET.fromstring(raw)
    out = []
    for node in root.iter():
        tag = node.tag.split("}")[-1]
        if tag not in ("item", "entry"):
            continue
        fields = {}
        for child in node:
            ctag = child.tag.split("}")[-1].lower()
            if ctag == "link" and not (child.text or "").strip():
                fields.setdefault("link", child.get("href", ""))
            elif ctag in ("title", "link", "description", "summary", "encoded", "content",
                           "pubdate", "published", "updated", "date"):
                fields.setdefault(ctag, (child.text or "").strip())
        # Some publishers put the useful English article excerpt in RSS content:encoded,
        # while description contains only a placeholder such as "[...]".
        summary_candidates = [fields.get("description"), fields.get("summary"),
                              fields.get("encoded"), fields.get("content")]
        # Clean HTML before testing for placeholders: feeds often wrap "[...]" in <p> tags.
        clean_candidates = [_clean_text(value) for value in summary_candidates if value]
        summary = next((value for value in clean_candidates
                        if value and not re.fullmatch(
                            r"\s*(?:\[\s*(?:(?:\.\s*){2,}|…)\s*\]|…+|\.{3,})\s*", value)), "")
        out.append({
            "title": _clean_text(fields.get("title")),
            "url": (fields.get("link") or "").strip(),
            "summary": summary[:300],
            "image": _feed_image(node, summary_candidates),
            "published": _parse_date(fields.get("pubdate") or fields.get("published")
                                     or fields.get("updated") or fields.get("date")),
        })
    return out


_SENTENCE_END = re.compile(r"[.!?](?:\s|$)")


def looks_like_menu(text):
    """True for website menu text ("APOD Science Archive Submissions Index Search ..."),
    which some pages give instead of a summary. Real summaries are sentences."""
    text = (text or "").strip()
    if not text:
        return False
    words = re.findall(r"[^\W\d_][\w'’-]*", text[:200])[:15]
    if len(words) < 6:
        return False
    capitalised = sum(w[0].isupper() for w in words) / len(words)
    return capitalised >= 0.6 and not _SENTENCE_END.search(text[:120])


def is_routine(title, source):
    """True for routine official notices listed in news_config (e.g. RBI auction results)."""
    patterns = cfg.SKIP_TITLE_LISTS.get(source.get("skip_titles"), [])
    low = (title or "").lower()
    return any(re.search(p, low) for p in patterns)


def clean_summary(summary):
    """Hide a 'summary' that is really menu text; the headline is enough then."""
    return "" if looks_like_menu(summary) else summary


# ----------------------------------------------------------------------------- filtering
def _host_allowed(url, domains):
    host = (urllib.parse.urlparse(url).hostname or "").lower()
    return any(host == d or host.endswith("." + d) for d in domains)


def unwanted_reason(title, summary, url):
    """Return why an item is unwanted, or None if it is fine."""
    low_url = (url or "").lower()
    for part in cfg.BLOCK_URL_PARTS:
        if part in low_url:
            return f"link type {part}"
    text = f" {title} {summary} ".lower()
    for word in list(cfg.BLOCK_WORDS) + list(cfg.BLOCK_TRADING):
        if word in text:
            return f"blocked word '{word.strip()}'"
    return None


def _contains_arabic(text):
    """True when text contains Arabic-script characters; this personal reader is English-only."""
    return any("\u0600" <= ch <= "\u06ff" or "\u0750" <= ch <= "\u077f"
               or "\u08a0" <= ch <= "\u08ff" for ch in (text or ""))


def _tokens(title):
    words = re.findall(r"[a-z0-9]+", title.lower())
    return {w for w in words if w not in _STOP and len(w) > 2}


def _same_story(a, b):
    if not a or not b:
        return False
    inter = len(a & b)
    return inter >= 3 and inter / len(a | b) >= 0.4


def _accept(entry, source, now, stats):
    if not entry["title"] or not entry["url"]:
        stats["invalid"] += 1
        return None
    if _contains_arabic(entry["title"]):
        stats["language_filtered"] += 1
        return None
    # Keep an English headline even when the publisher supplies an Arabic description.
    if _contains_arabic(entry["summary"]):
        entry = {**entry, "summary": ""}
    if looks_like_menu(entry["summary"]):
        entry = {**entry, "summary": ""}
    if not _host_allowed(entry["url"], source["domains"]):
        stats["off_domain"] += 1
        return None
    published = entry["published"]
    max_age = cfg.MAX_AGE_BY_CATEGORY.get(source["category"], cfg.MAX_AGE_HOURS)
    if published is None or (now - published) > dt.timedelta(hours=max_age) \
            or published > now + dt.timedelta(hours=1):
        stats["stale_or_undated"] += 1
        return None
    keys = source.get("keywords")
    if keys and not any(k in f"{entry['title']} {entry['summary']}".lower() for k in keys):
        stats["off_topic"] += 1
        return None
    if any(part in entry["url"].lower() for part in source.get("skip_urls", ())):
        stats["unwanted"] += 1
        return None
    if unwanted_reason(entry["title"], entry["summary"], entry["url"]):
        stats["unwanted"] += 1
        return None
    if is_routine(entry["title"], source):
        stats["routine"] += 1
        return None
    return {**entry, "source": source["name"], "outlet": source["domains"][0], "tier": source["tier"],
            "category": source["category"], "tokens": _tokens(entry["title"])}


def _has_word(text, words):
    return any(re.search(r"(?<![a-z])" + re.escape(w.strip()) + (r"(?![a-z])" if not w.endswith(" ") else ""), text)
               for w in words)


def is_pravasi(item):
    """News for Indians living in the Gulf: a Gulf place plus a pravasi topic, or a strong word."""
    if item.get("category") in cfg.PRAVASI_SKIP_CATEGORIES:
        return False
    text = f" {item.get('title', '')} {item.get('summary', '')} ".lower()
    if _has_word(text, cfg.PRAVASI_STRONG):
        return True
    return _has_word(text, cfg.PRAVASI_PLACES) and _has_word(text, cfg.PRAVASI_TOPICS)


def _is_picture(item):
    return bool(re.search(cfg.PICTURE_TITLE_PATTERN, item.get("title", "").lower()))


def _take_picture(items):
    """The newest picture-of-the-day post, shaped for the Learn tab, or None."""
    pictures = [i for i in items if _is_picture(i)]
    if not pictures:
        return None
    p = max(pictures, key=lambda i: i["published"])
    title = re.sub(r"(?i)^apod:\s*", "", p["title"])
    title = re.split(r"\s+[–-]\s+", title, maxsplit=1)[-1]  # drop the "2026 December 20 –" date part
    return {"title": title, "url": p["url"], "summary": p.get("summary", ""), "image": p.get("image", ""),
            "source": p["source"], "published": p["published"].isoformat()}


# ----------------------------------------------------------------------------- grouping & ranking
def group_stories(items):
    """Group items about the same event (within a category) across outlets."""
    groups = []
    for item in sorted(items, key=lambda x: x["published"], reverse=True):
        for g in groups:
            # Compare against the group's first headline, not a growing token union.
            # A union can create a chain that accidentally merges two different events.
            if g["category"] == item["category"] and _same_story(g["anchor_tokens"], item["tokens"]):
                g["items"].append(item)
                break
        else:
            groups.append({"category": item["category"], "anchor_tokens": set(item["tokens"]), "items": [item]})
    return groups


_TIER_RANK = {"official": 0, "major": 1, "regional": 2}


def _publishers(group):
    seen = {}
    for it in group["items"]:
        seen.setdefault(it["outlet"], it)  # two feeds of one outlet count once
    return seen


def _story(group, now):
    pubs = _publishers(group)
    lead = min(pubs.values(), key=lambda i: (_TIER_RANK[i["tier"]], -i["published"].timestamp()))
    newest = max(i["published"] for i in group["items"])
    hours_old = (now - newest).total_seconds() / 3600
    official = any(i["tier"] == "official" for i in pubs.values())
    score = 10 * len(pubs) + (8 if official else 0) - 0.2 * hours_old
    return {
        "category": group["category"],
        "title": lead["title"],
        "summary": lead["summary"],
        "url": lead["url"],
        "lead_source": lead["source"],
        "sources": [{"name": i["source"], "url": i["url"]} for i in pubs.values()],
        "n_sources": len(pubs),
        "official": official,
        "published": newest.isoformat(),
        "score": round(score, 2),
        "image": lead.get("image") or next((i["image"] for i in pubs.values() if i.get("image")), ""),
        "confirmation": ("Explainer" if group["category"] in cfg.EXPLAINER_CATEGORIES
                         else "Official source" if official and len(pubs) == 1
                         else f"Reported by {len(pubs)} outlets" if len(pubs) > 1
                         else "Single source"),
    }


def _enough_support(group):
    pubs = _publishers(group)
    if any(i["tier"] == "official" for i in pubs.values()):
        return True
    need = 1 if group["category"] in cfg.SINGLE_SOURCE_OK else cfg.MIN_PUBLISHERS
    return len(pubs) >= need


# ----------------------------------------------------------------------------- main entry
def build_digest(now=None, fetch=_http_get, sources=None):
    """Fetch every feed and return the digest. `fetch(url)` can be replaced for testing."""
    now = now or dt.datetime.now(dt.timezone.utc)
    sources = [s for s in (sources or cfg.SOURCES) if s["category"] not in cfg.MUTED_CATEGORIES]
    stats_by_source, accepted = {}, []

    def work(src):
        stats = dict(fetched=0, kept=0, invalid=0, off_domain=0, stale_or_undated=0,
                     off_topic=0, language_filtered=0, unwanted=0, routine=0, error=None)
        kept = []
        try:
            entries = parse_feed(fetch(src["url"]), src)
            stats["fetched"] = len(entries)
            for e in entries:
                # Some local publishers expose only a placeholder in RSS. For those
                # stories, try the publisher's own page for an English excerpt.
                if looks_like_menu(e.get("summary")):
                    e = {**e, "summary": ""}  # menu text is no summary; try the page itself
                if not e.get("summary") and e.get("url") and _host_allowed(e["url"], src["domains"]):
                    summary, image = _article_page(e["url"], src["domains"])
                    e = {**e, "summary": summary, "image": e.get("image") or image}
                item = _accept(e, src, now, stats)
                if item:
                    kept.append(item)
            stats["kept"] = len(kept)
        except Exception as exc:  # one broken feed must never stop the digest
            stats["error"] = f"{type(exc).__name__}: {exc}"[:160]
        return src, stats, kept

    with ThreadPoolExecutor(max_workers=6) as pool:
        for src, stats, kept in pool.map(work, sources):
            key = f"{src['name']} [{src['category']}]"
            stats_by_source[key] = stats
            accepted.extend(kept)

    picture = _take_picture(accepted)
    accepted = [i for i in accepted if not _is_picture(i)]
    accepted = [{**i, "category": "Pravasi"} if is_pravasi(i) else i for i in accepted]
    groups = group_stories(accepted)
    dropped_weak = sum(1 for g in groups if not _enough_support(g))
    stories = [_story(g, now) for g in groups if _enough_support(g)]

    sections = {}
    for cat in cfg.CATEGORY_ORDER:
        if cat in cfg.MUTED_CATEGORIES:
            continue
        ranked = sorted((s for s in stories if s["category"] == cat), key=lambda s: -s["score"])
        if ranked:
            sections[cat] = ranked[: cfg.PER_CATEGORY.get(cat, 4)]

    if fetch is _http_get:  # not in the offline tests
        _add_missing_photos([s for ranked in sections.values() for s in ranked])

    ok = [k for k, v in stats_by_source.items() if not v["error"]]
    failed = [{"name": k, "error": v["error"]} for k, v in stats_by_source.items() if v["error"]]
    return {
        "generated_at": now.isoformat(),
        "sections": sections,
        "total_stories": sum(len(v) for v in sections.values()),
        "feeds_ok": len(ok),
        "feeds_total": len(stats_by_source),
        "feeds_failed": failed,
        "picture": picture,
        "unconfirmed_dropped": dropped_weak,
        "source_report": stats_by_source,
    }


def to_text(digest, tz_offset_hours=3, limit=3900):
    """Plain-text version for Telegram / email / terminal."""
    local = dt.datetime.fromisoformat(digest["generated_at"]) + dt.timedelta(hours=tz_offset_hours)
    lines = [f"Daily News - {local:%a %d %b %Y}"]
    for cat, stories in digest["sections"].items():
        lines.append(f"\n== {cat} ==")
        for s in stories:
            tag = "" if s["confirmation"] != "Single source" else f" ({s['confirmation'].lower()}: {s['lead_source']})"
            lines.append(f"- {s['title']}{tag}\n  {s['url']}")
    if not digest["sections"]:
        lines.append("\nNo confirmed stories right now. Feeds may be unreachable.")
    lines.append(f"\nSources working: {digest['feeds_ok']}/{digest['feeds_total']}")
    return "\n".join(lines)[:limit]


def to_notification(digest, per_category=3, limit=3500):
    """Short headline list for a phone notification (full links live in the app)."""
    lines = []
    word = (digest.get("learn") or {}).get("word")
    if word:  # first, so a long list can never cut it off
        lines += [f"WORD OF THE DAY: {word['word']} ({word.get('meaning', '')})", ""]
    for cat, stories in digest["sections"].items():
        lines.append(cat.upper())
        for s in stories[:per_category]:
            lines.append(f"- {s['title']}")
        lines.append("")
    text = "\n".join(lines).strip() or "No confirmed stories right now."
    raw = text.encode("utf-8")[:limit]
    return raw.decode("utf-8", errors="ignore")
