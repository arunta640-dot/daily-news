"""Look and feel for the Daily News page. Pure HTML/CSS strings, so it is easy to test and restyle."""
import datetime as dt
import re
import html

import news_config as cfg

# One colour per category (like metro lines). Light and dark variants live in the CSS below.
CAT_CLASS = {"Money": "c-money", "Pravasi": "c-pravasi", "Kerala": "c-kerala", "India": "c-india", "Bahrain": "c-bahrain", "Gulf": "c-gulf", "World": "c-world", "Explained": "c-explain", "Economy": "c-econ",
             "Health": "c-health", "Technology": "c-tech", "Science": "c-sci", "Sports": "c-sport"}

CSS = """
@import url('https://fonts.googleapis.com/css2?family=Schibsted+Grotesk:wght@400;500;700;800&display=swap');
/* Text: 13, 15, 18, 24, 32. Gaps: 8, 16, 24, 32 (4 only inside small items). */
:root{--bg:#f3f1ec;--surface:#fff;--ink:#1b232c;--muted:#56606d;--line:#dcd7cd;--link:#1d5fd0;--sun:#f5a83c;
--s1:.8125rem;--s2:.9375rem;--s3:1.125rem;--s4:1.5rem;--s5:2rem;
--c-pravasi:#b4462a;--c-kerala:#2f8a3e;--c-india:#c65f00;--c-bahrain:#087f8c;--c-gulf:#c8102e;--c-world:#1d5fd0;--c-econ:#0f8a5f;--c-health:#b02a80;--c-explain:#8a5a2b;--c-tech:#6444d0;--c-sci:#0a7f98;--c-sport:#8c6a0e;--c-learn:#7a4fd0;--c-money:#a06a00}
@media (prefers-color-scheme:dark){:root{--bg:#0e1217;--surface:#171d25;--ink:#eef2f6;--muted:#9aa7b6;--line:#2b3541;--link:#7fadff;
--c-pravasi:#ff8a65;--c-kerala:#6fcf7f;--c-india:#ff9a3d;--c-bahrain:#4cc4cf;--c-gulf:#ff5a73;--c-world:#6fa3ff;--c-econ:#45c796;--c-health:#ee6fbf;--c-explain:#d9a566;--c-tech:#a08cff;--c-sci:#4cc4dd;--c-sport:#e0b54a;--c-learn:#b69cff;--c-money:#f5c04f}}
/* Streamlit version (app.py) */
.stApp{background:var(--bg)}
header[data-testid="stHeader"],footer,#MainMenu{display:none!important}
.block-container{max-width:720px!important;padding:16px 16px 64px!important}

.dn,.dn *{font-family:'Schibsted Grotesk',system-ui,-apple-system,'Segoe UI',sans-serif;box-sizing:border-box}
.dn{color:var(--ink);font-size:var(--s2);line-height:1.5}
.dn a{color:inherit;text-decoration:none}
.dn a.hl:hover{text-decoration:underline;text-underline-offset:3px}
.dn a:focus-visible,.dn button:focus-visible{outline:3px solid var(--link);outline-offset:2px;border-radius:4px}
.c-money{--c:var(--c-money)}.c-pravasi{--c:var(--c-pravasi)}.c-kerala{--c:var(--c-kerala)}.c-india{--c:var(--c-india)}.c-bahrain{--c:var(--c-bahrain)}.c-gulf{--c:var(--c-gulf)}.c-world{--c:var(--c-world)}.c-explain{--c:var(--c-explain)}.c-econ{--c:var(--c-econ)}.c-health{--c:var(--c-health)}.c-tech{--c:var(--c-tech)}.c-sci{--c:var(--c-sci)}.c-sport{--c:var(--c-sport)}.c-learn{--c:var(--c-learn)}

/* Page heading: the same three lines on every tab, so nothing jumps */
.mast{padding:8px 0 16px}
.dn .mast h1{font-size:var(--s5);font-weight:800;letter-spacing:-.03em;line-height:1.25;margin:0!important;padding:0!important}
.mast .kicker,.mast .state{font-size:var(--s1);line-height:1.5;color:var(--muted)}
.mast .kicker{font-weight:700;color:var(--ink)}

/* Filters */
.toolbar{margin:0 0 24px}
.story-search{display:block;width:100%;height:48px;border:1px solid var(--line);border-radius:12px;padding:0 16px;margin:0 0 16px;background:var(--surface);color:var(--ink);font:inherit;font-size:1rem;outline:none}
.story-search::placeholder{color:var(--muted);opacity:1}
.story-search:focus{border-color:var(--link);box-shadow:0 0 0 3px color-mix(in srgb,var(--link) 25%,transparent)}
.filterbar,.archive-nav{display:flex;gap:8px;overflow-x:auto;margin:0 -16px;padding:0 16px;scrollbar-width:none}
.filterbar::-webkit-scrollbar,.archive-nav::-webkit-scrollbar{display:none}
.filter-chip,.archive-date-chip{flex:none;min-height:40px;border:1px solid var(--line);border-radius:12px;background:var(--surface);color:var(--ink);padding:0 16px;font:inherit;font-size:var(--s1);font-weight:500;cursor:pointer;transition:background .15s,color .15s}
.filter-chip[aria-pressed="true"]{background:var(--ink);border-color:var(--ink);color:var(--bg);font-weight:700}
.archive-nav{margin-bottom:32px}
.no-results,.empty{background:var(--surface);border-radius:16px;padding:16px;margin:16px 0;color:var(--muted)}
.empty strong{display:block;font-size:var(--s3);color:var(--ink);margin-bottom:4px}

/* The news line: each subject is a coloured line, each story a stop, and the number is how many outlets reported it */
.story{position:relative;padding:0 0 24px 40px;break-inside:avoid}
.story:before{content:"";position:absolute;left:calc(.75rem - 1.5px);top:.75rem;bottom:-.75rem;width:3px;background:var(--c)}
.story:not(:has(~ .story:not([hidden]))):before{display:none}
.stop{position:absolute;left:0;top:0;width:1.5rem;height:1.5rem;border-radius:50%;border:3px solid var(--c);background:var(--bg);color:var(--ink);font-size:var(--s1);font-weight:800;line-height:1;display:grid;place-items:center;font-variant-numeric:tabular-nums}
.stop.full{background:var(--c);color:var(--bg)}
.hl{display:block;font-size:var(--s3);font-weight:700;line-height:1.35;letter-spacing:-.01em;overflow-wrap:anywhere}
.cat{font-size:var(--s1);font-weight:700;line-height:1.5rem}
.story .sum{margin:4px 0 0}
.sum{color:var(--muted);display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}
.meta{display:flex;flex-wrap:wrap;gap:0 8px;margin-top:8px;font-size:var(--s1);color:var(--muted)}
.meta>span+span:not(.src):before{content:"·";margin-right:8px}
.meta .conf{font-weight:700;color:var(--ink)}
.meta .src{flex-basis:100%;display:-webkit-box;-webkit-line-clamp:1;-webkit-box-orient:vertical;overflow:hidden;overflow-wrap:anywhere}
.source-link{text-decoration:underline!important;text-decoration-color:var(--line)!important;text-underline-offset:3px}
.source-link:hover{color:var(--link)!important}

.lead{display:block;background:var(--surface);border-radius:16px;padding:16px;margin:0 0 32px;overflow:hidden}

.lead .cat:before{content:"";display:inline-block;width:8px;height:8px;border-radius:50%;background:var(--c);margin-right:8px}
.lead .hl{font-size:var(--s4);font-weight:800;line-height:1.25;letter-spacing:-.02em}
.lead .sum{margin:8px 0 0;-webkit-line-clamp:3}

.sec{margin:0 0 16px}
.dn .sec h2,.dn .archive-day h2{font-size:var(--s4);font-weight:800;letter-spacing:-.02em;line-height:1.3;margin:0 0 16px;padding:0!important;break-after:avoid}
.archive-day{margin:0 0 24px;scroll-margin-top:16px}
.archive-cat{font-size:var(--s1);font-weight:700;margin:0 0 8px;break-after:avoid}
.searchable-story[hidden],.lead[hidden],.sec[hidden],.archive-day[hidden],.archive-group[hidden]{display:none!important}
.sr-only{position:absolute;width:1px;height:1px;padding:0;margin:-1px;overflow:hidden;clip:rect(0,0,0,0);white-space:nowrap;border:0}

/* Money rates */
.rates{background:var(--surface);border-radius:16px;padding:16px;margin:0 0 24px;break-inside:avoid}
.rate-row{display:grid;grid-template-columns:repeat(auto-fit,minmax(8.5rem,1fr));gap:16px}
.rate .what,.rate .move{font-size:var(--s1);color:var(--muted)}
.rate .what{font-weight:700;color:var(--ink)}
.rate .big{font-size:var(--s4);font-weight:800;letter-spacing:-.02em;line-height:1.35;white-space:nowrap}
.rate.wide{grid-column:1/-1;border-top:1px solid var(--line);padding-top:16px;display:flex;flex-wrap:wrap;justify-content:space-between;align-items:baseline;gap:0 16px}
.rate.wide .what{flex-basis:100%}
.rates details{border-top:1px solid var(--line);margin-top:16px}
.rates summary{display:flex;align-items:center;min-height:40px;margin-bottom:-12px;font-weight:700;color:var(--link);cursor:pointer;list-style:none}
.rates summary::-webkit-details-marker{display:none}
.rates details[open] summary{margin-bottom:0}
.rates table{width:100%;table-layout:fixed;border-collapse:collapse;margin-bottom:16px;font-size:var(--s1)}
.rates th,.rates td{padding:8px 0;border-bottom:1px solid var(--line);text-align:right;font-weight:500;vertical-align:top}
.rates th:first-child,.rates td:first-child{text-align:left;width:50%}
.rates thead th{color:var(--muted)}
.rates .note{font-size:var(--s1);color:var(--muted);margin:8px 0 0}
.rates[hidden]{display:none!important}

/* Learn */
.card{background:var(--surface);border-radius:16px;padding:16px;margin:0 0 16px;overflow:hidden;break-inside:avoid}
.card .label{font-size:var(--s1);font-weight:700;line-height:1.5rem}
.card .label:before{content:"";display:inline-block;width:8px;height:8px;border-radius:50%;background:var(--c);margin-right:8px}
.dn .card h3{font-size:var(--s3);font-weight:700;line-height:1.35;margin:4px 0 0;padding:0}
.card p{margin:8px 0 0;color:var(--muted)}
.card .more{display:inline-flex;align-items:center;min-height:40px;margin:8px 0 -8px;font-weight:700;color:var(--link)}
.word .w{font-size:var(--s5);font-weight:800;letter-spacing:-.03em;line-height:1.25;overflow-wrap:anywhere}
.word .say{font-size:var(--s1);color:var(--muted)}
.dn .card .mean{color:var(--ink)}
.card .pic{display:block;width:calc(100% + 32px);margin:-16px -16px 16px;aspect-ratio:16/9;object-fit:cover;background:var(--line)}
.card.picture p{display:-webkit-box;-webkit-line-clamp:6;-webkit-box-orient:vertical;overflow:hidden}
.otd{list-style:none;margin:8px 0 0;padding:0}
.dn .otd li{display:grid;grid-template-columns:3rem 1fr;gap:8px;padding:8px 0;margin:0;border-top:1px solid var(--line)}
.otd li:first-child{border-top:0!important}
.otd b{font-variant-numeric:tabular-nums}
.foot{color:var(--muted);font-size:var(--s1);margin:16px 0 0}
details.foot{background:var(--surface);border-radius:16px;padding:16px}
details.foot summary{cursor:pointer;font-weight:700}
details.foot ul{margin:8px 0 0;padding-left:16px}
@media(min-width:960px){.flow{columns:2;column-gap:48px}.flow>.sec{break-inside:avoid-column}
.lead{padding:24px}
.rate-row{grid-template-columns:1fr 1fr}
.filterbar,.archive-nav{flex-wrap:wrap}}
"""


def _e(text):
    return html.escape(text or "", quote=True)


def ago(iso, now=None):
    now = now or dt.datetime.now(dt.timezone.utc)
    mins = max(0, int((now - dt.datetime.fromisoformat(iso)).total_seconds() // 60))
    if mins < 60:
        return f"{max(mins, 1)} min ago"
    hours = mins // 60
    return f"{hours} h ago" if hours < 24 else f"{hours // 24} d ago"


def _confirmation(story):
    n = story["n_sources"]
    if story.get("confirmation") == "Explainer":
        label = "Explainer"
    elif story["official"] and n == 1:
        label = "Official source"
    else:
        label = f"{n} outlets" if n > 1 else "1 outlet"
    return f'<span class="conf">{label}</span>'


def _stop(story):
    """The stop on the news line: how many outlets reported it, a tick for an official source, i for an explainer."""
    n = story["n_sources"]
    if story.get("confirmation") == "Explainer":
        return '<span class="stop full" aria-hidden="true">i</span>'
    if story["official"] and n == 1:
        return '<span class="stop full" aria-hidden="true">✓</span>'
    return f'<span class="stop" aria-hidden="true">{n}</span>'


def _ago(story, now):
    return f'<span><time datetime="{_e(story["published"])}">{_e(ago(story["published"], now))}</time></span>'


def _source_links(story):
    links = []
    for source in story.get("sources", []):
        name = _e(source.get("name", "Source"))
        url = _e(source.get("url", ""))
        if url:
            links.append(f'<a class="source-link" href="{url}" target="_blank" rel="noopener">{name}</a>')
        else:
            links.append(name)
    return ", ".join(links)


def _meta(story, now):
    sources = _source_links(story)
    return (f'<div class="meta">{_confirmation(story)}{_ago(story, now)}'
            f'<span class="src">{sources}</span></div>')


def _slug(cat):
    return "sec-" + "".join(ch if ch.isalnum() else "-" for ch in cat.lower())


def _picture(url, alt):
    """An image tag for a publisher's own picture (https only), loaded only when scrolled to."""
    if not (url or "").startswith("https://"):
        return ""
    return f'<img class="pic" src="{_e(url)}" alt="{_e(alt)}" loading="lazy" decoding="async" referrerpolicy="no-referrer">'


def lead_html(story, now):
    cls = CAT_CLASS.get(story["category"], "c-world")
    summary = f'<p class="sum">{_e(story["summary"])}</p>' if story["summary"] else ""
    return (f'<article class="lead searchable-story {cls}" data-category="{_e(story["category"])}">'
            f'<div class="cat">{_e(story["category"])}</div><a class="hl" href="{_e(story["url"])}" target="_blank" rel="noopener">{_e(story["title"])}</a>'
            f'{summary}{_meta(story, now)}</article>')


def story_html(story, now):
    summary = f'<p class="sum">{_e(story["summary"])}</p>' if story["summary"] else ""
    cls = CAT_CLASS.get(story["category"], "c-world")
    return (f'<article class="story searchable-story {cls}" data-category="{_e(story["category"])}">{_stop(story)}'
            f'<a class="hl" href="{_e(story["url"])}" target="_blank" rel="noopener">{_e(story["title"])}</a>{summary}{_meta(story, now)}</article>')


def _must_know_story_html(story):
    cls = CAT_CLASS.get(story["category"], "c-world")
    summary = f'<p class="sum">{_e(story["summary"])}</p>' if story["summary"] else ""
    why = f'In the news for {story["days_seen"]} days' if story["days_seen"] > 1 else ""
    sources = _source_links(story)
    return (f'<article class="story mk searchable-story {cls}" data-category="{_e(story["category"])}">{_stop(story)}'
            f'<div class="cat">{_e(story["category"])}</div><a class="hl" href="{_e(story["url"])}" target="_blank" rel="noopener">{_e(story["title"])}</a>{summary}'
            f'<div class="meta">{_confirmation(story)}{f"<span>{_e(why)}</span>" if why else ""}'
            f'<span class="src">{sources}</span></div></article>')


def search_toolbar(categories, placeholder="Search headlines and summaries…"):
    chips = ['<button class="filter-chip" type="button" data-filter="all" aria-pressed="true">All</button>']
    chips.extend(f'<button class="filter-chip" type="button" data-filter="{_e(cat)}" aria-pressed="false">{_e(cat)}</button>' for cat in categories)
    return ('<div class="toolbar"><label><span class="sr-only">Search stories</span>'
            f'<input class="story-search" type="search" autocomplete="off" placeholder="{_e(placeholder)}"></label>'
            f'<div class="filterbar" aria-label="Filter by category">{"".join(chips)}</div>'
            '<p class="no-results" hidden>No stories match your search. Try another word or category.</p></div>')


def must_know_html(result):
    parts = ['<div class="dn"><div class="mast"><div class="kicker">7-day catch-up</div><h1>Must know</h1>']
    if result["stories"]:
        parts.append(f'<div class="state">{result["days_covered"]} saved daily editions available</div></div>')
        parts.append(search_toolbar(sorted({s["category"] for s in result["stories"]})))
        parts.append('<div class="mk-list flow">' + "".join(_must_know_story_html(s) for s in result["stories"]) + '</div>')
    else:
        parts.append('<div class="state">The most important stories first</div></div><div class="empty"><strong>Nothing qualifies yet</strong>'
                     'Stories appear here when an official source or several outlets report them, or when they stay in the news for days.</div>')
    parts.append('<p class="foot">Must know picks from India, Kerala, Bahrain, Gulf, pravasi, world, money and health news. '
                 'Sports, tech and science stay in Today.</p></div>')
    return "".join(parts)


def archive_html(history, now=None):
    now = now or dt.datetime.now(dt.timezone.utc)
    days = list(reversed(history or []))
    categories = sorted({cat for day in days for cat in day.get("sections", {})})
    parts = ['<div class="dn"><div class="mast"><div class="kicker">Previous editions</div><h1>Archive</h1>'
             '<div class="state">Up to 30 days of saved news</div></div>',
             search_toolbar(categories, "Search the news archive…")]
    if not days:
        parts.append('<div class="empty"><strong>No archived editions yet</strong>Daily editions will appear here after the next news update.</div>')
    else:
        date_buttons = []
        for day in days:
            date_value = day.get("date", "")
            try:
                short_label = dt.date.fromisoformat(date_value).strftime("%d %b")
            except ValueError:
                short_label = date_value
            date_buttons.append(f'<button class="archive-date-chip" type="button" data-date-target="archive-{_e(date_value)}">{_e(short_label)}</button>')
        parts.append(f'<nav class="archive-nav" aria-label="Jump to edition">{"".join(date_buttons)}</nav>')
    for day in days:
        try:
            label = dt.date.fromisoformat(day["date"]).strftime("%A, %d %B %Y")
        except (KeyError, ValueError):
            label = day.get("date", "Previous edition")
        date_id = "archive-" + day.get("date", "")
        parts.append(f'<section class="archive-day" id="{_e(date_id)}"><h2>{_e(label)}</h2><div class="flow">')
        for cat, stories in day.get("sections", {}).items():
            if stories:
                cls = CAT_CLASS.get(cat, "c-world")
                parts.append(f'<div class="archive-group {cls}"><div class="archive-cat">{_e(cat)}</div>'
                             + "".join(story_html(story, now) for story in stories) + '</div>')
        parts.append('</div></section>')
    parts.append('<p class="foot">Archive editions are saved by the daily workflow. Up to 30 days are retained.</p></div>')
    return "".join(parts)


def pick_lead(stories):
    """The big top card: official or widely reported news first; explainers and local incidents avoided."""
    news = [s for s in stories if s.get("confirmation") != "Explainer"]
    if not news:
        return None

    def rank(s):
        text = s["title"].lower()
        strong = s["official"] or s["n_sources"] >= cfg.LEAD_MIN_OUTLETS
        demoted = (any(w in text for w in cfg.LEAD_DEMOTE_WORDS)
                   or any(re.search(p, text) for p in getattr(cfg, "LEAD_DEMOTE_TITLE_PATTERNS", [])))
        return (strong and not demoted, not demoted, s["score"])
    return max(news, key=rank)


def _indian(number):
    """79132 -> 79,132 and 1234567 -> 12,34,567 (Indian commas)."""
    text = str(int(number))
    head, tail = text[:-3], text[-3:]
    return (re.sub(r"(?<=\d)(?=(\d\d)+$)", ",", head) + "," if head else "") + tail


def _move(move):
    if not move:
        return ""
    day = dt.date.fromisoformat(move["since"])
    if abs(move["pct"]) < 0.05:
        return f"Same as {day.day} {day:%b}"
    word = "Up" if move["pct"] > 0 else "Down"
    return f"{word} {abs(move['pct']):.1f}% since {day.day} {day:%b}"


def _pct(move):
    return f"{move['pct']:+.1f}%".replace("-", "−") if move else "–"


def rates_html(money, local_offset_hours=3):
    """Gold and rupee rates. Facts only; empty when no rate could be read."""
    gold, rupee = (money or {}).get("gold"), (money or {}).get("rupee")
    tiles, rows, moves, links = [], [], [], []
    if gold:
        tiles.append('<div class="rate"><div class="what">Gold, 22 carat, 1 g</div>'
                     f'<div class="big">BHD {gold["bhd"]["22"]:.3f}</div><div class="move">{_move(gold["moves"]["day"])}</div></div>')
        inr = gold.get("inr") or {}
        for key, label in (("22", "22 carat, 1 g"), ("24", "24 carat, 1 g"), ("pavan", "1 pavan (8 g, 22 carat)")):
            rupees = f'₹{_indian(inr[key])}' if key in inr else "–"
            rows.append(f'<tr><td>{label}</td><td>{gold["bhd"][key]:.3f}</td><td>{rupees}</td></tr>')
        moves.append(("Gold", gold["moves"]))
        links.append('<a class="source-link" href="https://xaus.com" target="_blank" rel="noopener">xaus.com</a>')
    if rupee:
        tiles.append('<div class="rate"><div class="what">1 dinar in rupees</div>'
                     f'<div class="big">₹{rupee["inr_per_bhd"]:.2f}</div><div class="move">{_move(rupee["moves"]["day"])}</div></div>')
        moves.append(("Dinar in rupees", rupee["moves"]))
        links.append('<a class="source-link" href="https://frankfurter.dev" target="_blank" rel="noopener">European Central Bank rates</a>')
    share = (money or {}).get("nifty")
    if share:
        whole, part = f'{share["value"]:.2f}'.split(".")
        tiles.append('<div class="rate wide"><div class="what">Nifty 50, India\'s share market</div>'
                     f'<div class="big">{_indian(whole)}.{part}</div><div class="move">{_move(share["moves"]["day"])}</div></div>')
        moves.append(("Nifty 50", share["moves"]))
        links.append('<a class="source-link" href="https://www.nseindia.com" target="_blank" rel="noopener">National Stock Exchange</a>')
    if not tiles:
        return ""
    prices = ('<table><thead><tr><th>Gold</th><th>BHD</th><th>Rupees</th></tr></thead><tbody>' + "".join(rows) + '</tbody></table>') if rows else ""
    change = ('<table><thead><tr><th>Change in</th><th>1 week</th><th>1 month</th></tr></thead><tbody>'
              + "".join(f'<tr><td>{n}</td><td>{_pct(m["week"])}</td><td>{_pct(m["month"])}</td></tr>' for n, m in moves) + '</tbody></table>')
    notes = []
    if gold:
        notes.append("This is the world gold rate. Shops charge more, for making and tax, and India also adds import duty.")
    if rupee:
        notes.append("Exchange houses usually give a little less than this rupee rate.")
    if share:
        day = dt.date.fromisoformat(share["date"])
        notes.append(f"Nifty is the closing value of {day.day} {day:%B}.")
    source_text = ", ".join(links[:-1]) + " and " + links[-1] if len(links) > 1 else links[0]
    return (f'<div class="rates"><div class="rate-row">{"".join(tiles)}</div><details><summary>More rates</summary>{prices}{change}'
            f'<p class="note">{" ".join(notes)}</p><p class="note">From {source_text}.</p></details></div>')


def page_html(digest, now=None, local_offset_hours=3):
    now = now or dt.datetime.now(dt.timezone.utc)
    local = now + dt.timedelta(hours=local_offset_hours)
    parts = ['<div class="dn">',
             f'<div class="mast"><div class="kicker">{local:%A, %d %B %Y}</div><h1>Today</h1>'
             f'<div class="state">Updated {local:%H:%M} Bahrain time · {digest["feeds_ok"]} of {digest["feeds_total"]} sources read</div></div>']
    sections = digest["sections"]
    rates = rates_html(digest.get("money"), local_offset_hours)
    if not sections:
        parts.append('<div class="empty"><strong>No confirmed stories right now</strong>'
                     'The news sources may be unreachable. Press Refresh in a minute, or open the source report below.</div>')
    else:
        parts.append(search_toolbar(sorted(set(sections) | ({"Money"} if rates else set()))))
        top = pick_lead([s for stories in sections.values() for s in stories])
        if top:
            parts.append(lead_html(top, now))
        parts.append('<div class="flow">')
        if rates and "Money" not in sections:
            sections = {"Money": [], **sections}
        for cat, stories in sections.items():
            rest = [s for s in stories if s is not top]
            if not rest and not (cat == "Money" and rates):
                continue
            extra = rates if cat == "Money" else ""
            parts.append(f'<section class="sec {CAT_CLASS.get(cat, "c-world")}" id="{_slug(cat)}"><h2>{_e(cat)}</h2>{extra}'
                         + "".join(story_html(s, now) for s in rest) + "</section>")
        parts.append('</div>')
    parts.append(f'<p class="foot">{digest["total_stories"]} stories. {digest["unconfirmed_dropped"]} stories were left out '
                 f'because too few outlets reported them. The number beside each story shows how many outlets reported it.</p>')
    failed = digest.get("feeds_failed") or []
    if failed:
        rows = "".join(f'<li><b>{_e(f["name"])}</b>: {_e(f["error"])}</li>' for f in failed)
        parts.append(f'<details class="foot"><summary>{len(failed)} {"source" if len(failed) == 1 else "sources"} couldn\'t be read today</summary>'
                     f'<ul>{rows}</ul></details>')
    parts.append('</div>')
    return "".join(parts)


def learn_html(learn, now=None, local_offset_hours=3):
    """The Learn tab: a word, a space picture, one good article and a few moments from history."""
    now = now or dt.datetime.now(dt.timezone.utc)
    local = now + dt.timedelta(hours=local_offset_hours)
    learn = learn or {}
    parts = ['<div class="dn c-learn"><div class="mast">'
             f'<div class="kicker">{local:%A, %d %B %Y}</div><h1>Learn</h1>'
             '<div class="state">Something new every day</div></div>']
    cards = []
    word = learn.get("word")
    if word:
        say = " · ".join(x for x in (f"/{word['say']}/" if word.get("say") else "", word.get("kind", "")) if x)
        ex = f'<p class="ex">{_e(word["example"])}</p>' if word.get("example") else ""
        cards.append(f'<section class="card word c-learn"><div class="label">Word of the day</div>'
                     f'<div class="w">{_e(word["word"])}</div><div class="say">{_e(say)}</div>'
                     f'<p class="mean">{_e(word.get("meaning", ""))}</p>{ex}'
                     f'<a class="more" href="{_e(word["url"])}" target="_blank" rel="noopener">More at {_e(word["source"])}</a></section>')
    tip = learn.get("money_card")
    if tip:
        cards.append(f'<section class="card c-money"><div class="label">Money in 1 minute</div><h3>{_e(tip["title"])}</h3>'
                     f'<p>{_e(tip["text"])}</p><p class="mean"><b>Example:</b> {_e(tip["example"])}</p></section>')
    pic = learn.get("picture")
    if pic:
        summary = f'<p>{_e(pic["summary"])}</p>' if pic.get("summary") else ""
        cards.append(f'<section class="card picture c-sci">{_picture(pic.get("image"), pic["title"])}'
                     f'<div class="label">Space picture of the day</div><h3>{_e(pic["title"])}</h3>{summary}'
                     f'<a class="more" href="{_e(pic["url"])}" target="_blank" rel="noopener">See it at {_e(pic.get("source", "NASA"))}</a></section>')
    art = learn.get("article")
    if art:
        cards.append(f'<section class="card c-explain"><div class="label">Learn one thing today</div>'
                     f'<h3>{_e(art["title"])}</h3><p>{_e(art["summary"])}</p>'
                     f'<a class="more" href="{_e(art["url"])}" target="_blank" rel="noopener">Read the full article on Wikipedia</a></section>')
    days = learn.get("on_this_day") or []
    if days:
        rows = "".join(f'<li><b>{_e(str(d["year"]))}</b><a href="{_e(d["url"])}" target="_blank" rel="noopener">{_e(d["text"])}</a></li>'
                       for d in days)
        cards.append(f'<section class="card c-world"><div class="label">On this day</div><ul class="otd">{rows}</ul></section>')
    if cards:
        parts.append('<div class="flow">' + "".join(cards) + '</div>')
    else:
        parts.append('<div class="empty"><strong>Nothing to learn yet today</strong>'
                     "Couldn't load today's word and picture. They'll be back with the next update.</div>")
    parts.append('<p class="foot">The money card is written for this app and is not advice. Everything else is taken word for word from Merriam-Webster, NASA and Wikipedia.</p></div>')
    return "".join(parts)
