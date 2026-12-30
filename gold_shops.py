"""Real shop gold rates in Bahrain and in Kerala, each read from its own country's sources.

Several places are read and the middle price is shown, so one wrong or old price cannot spoil it.
Rates are board rates: before making charge and tax. Nothing is converted from one country to the other.
"""
import datetime as dt
import html
import re
import statistics

GULF_NEWS = "https://gulfnews.com/gold-forex/bahrain-gold-prices"
BAHRAIN_SHOPS = "https://goldratebahrain.com/jeweller-gold-rates-bahrain/"
JOS_ALUKKAS = "https://www.josalukkasonline.com/gold-rate-today/kerala"
KERALA_RATES = "https://keralagoldrates.in/"
GROWW = "https://groww.in/gold-rates/gold-rate-today-in-kerala"

MAX_AGE_DAYS = 4
# How far a shop rate may be from the world rate (India adds import duty, so its range is higher).
NORMAL = {"bahrain": (0.98, 1.15), "kerala": (1.0, 1.4)}
_MONTHS = "jan feb mar apr may jun jul aug sep oct nov dec".split()
_DATE = r"(\d{1,2}) ([A-Z][a-z]{2})[a-z]* (\d{4})"


def _text(raw):
    page = raw.decode("utf-8", errors="replace")
    page = re.sub(r"<(script|style)\b.*?</\1>", " ", page, flags=re.S | re.I)
    page = re.sub(r"<!--.*?-->", "", page, flags=re.S)
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", page)))


def _date(day, month, year):
    return dt.date(int(year), _MONTHS.index(month[:3].lower()) + 1, int(day))


def _num(value):
    return float(value.replace(",", ""))


def _near_year(day, month, today):
    """A date written without its year: take the one closest to today."""
    return min((_date(day, month, y) for y in (today.year - 1, today.year, today.year + 1)
                if not (int(day) == 29 and month[:3].lower() == "feb" and y % 4)), key=lambda d: abs((d - today).days))


def gulf_news(raw, today):
    rows = re.findall(_DATE + r" ([\d.]+) ([\d.]+) ([\d.]+) ([\d.]+)", _text(raw))
    series = sorted({_date(d, m, y): (float(k22), float(k24)) for d, m, y, k24, k22, _, _ in rows}.items())
    day, (k22, k24) = series[-1]
    return [{"name": "Gulf News", "url": GULF_NEWS, "22": k22, "24": k24, "date": day}], [(d, v[0]) for d, v in series]


def bahrain_shops(raw, today):
    text, out = _text(raw), []
    for label, name in (("Joyalukkas", "Joyalukkas"), ("Malabar Gold & Diamonds", "Malabar Gold")):
        m = re.search(re.escape(label) + r" source · (\d{1,2}) ([A-Z][a-z]{2})[^B]*?BHD ([\d.]+) \([^)]*\) BHD ([\d.]+)", text)
        if m:
            out.append({"name": name, "url": BAHRAIN_SHOPS, "22": float(m[3]), "24": float(m[4]),
                        "date": _near_year(m[1], m[2], today)})
    if not out:
        raise ValueError("no shop found")
    return out, []


def jos_alukkas(raw, today):
    text = _text(raw)
    updated = re.search(r"Updated on: (\d{1,2})-(\d{1,2})-(\d{2})", text)
    k24 = re.search(r"24K Gold / gram ₹ ?([\d,]+)", text)
    k22 = re.search(r"22K Gold / gram ₹ ?([\d,]+)", text)
    day = dt.date(2000 + int(updated[3]), int(updated[2]), int(updated[1]))
    history = text[text.index("22 Carat Gold Rate in kerala Per Gram"):]
    series = sorted({_date(d, m, y): _num(v) for d, m, y, v in re.findall(_DATE + r" ₹ ?([\d,]+)", history)}.items())
    return [{"name": "Jos Alukkas", "url": JOS_ALUKKAS, "22": _num(k22[1]), "24": _num(k24[1]), "date": day}], series


def kerala_rates(raw, today):
    m = re.search(r"Kerala gold rate today \(" + _DATE + r"\): 22 carat \(22K\) gold is ₹ ?([\d,]+) per gram", _text(raw))
    return [{"name": "Kerala Gold Rates", "url": KERALA_RATES, "22": _num(m[4]), "24": None, "date": _date(*m.groups()[:3])}], []


def groww(raw, today):
    text = _text(raw)
    m = re.search(r"gold price in Kerala stands at ₹ ?([\d,.]+) per gram for 24 karat.*?₹ ?([\d,.]+) per gram for 22 karat", text)
    d = re.search(r"updated: " + _DATE, text, re.I)
    return [{"name": "Groww", "url": GROWW, "22": _num(m[2]), "24": _num(m[1]), "date": _date(*d.groups())}], []


PLACES = {"bahrain": ((GULF_NEWS, gulf_news), (BAHRAIN_SHOPS, bahrain_shops)),
          "kerala": ((JOS_ALUKKAS, jos_alukkas), (KERALA_RATES, kerala_rates), (GROWW, groww))}


def _undo_early_date(shops, series, settled):
    """After midnight some sites put the new date on yesterday's rate. Give such rates their real day back."""
    trimmed = False
    while len(series) > 1 and series[-1][0] > settled and series[-1][1] == series[-2][1]:
        series, trimmed = series[:-1], True
    for shop in shops if trimmed else []:
        if shop["date"] > settled and shop["22"] == series[-1][1]:
            shop["date"] = series[-1][0]
    return series


def read_place(place, today, fetch, moves, world22=None, settled=None):
    """({'22', '24', 'pavan', 'date', 'moves', 'shops'} or None, errors). `world22` is the world rate in the same money;
    `settled` is the last day whose shop rate has surely been set."""
    shops, series, errors = [], [], []
    for url, parse in PLACES[place]:
        try:
            found, history = parse(fetch(url), today)
            shops += found
            series = series or history
        except Exception as exc:
            errors.append(f"Gold in {place.title()} ({url.split('/')[2]}): {type(exc).__name__}: {exc}"[:160])
    series = _undo_early_date(shops, series, settled or today)
    low, high = NORMAL[place]
    good = []
    for shop in shops:
        old = not -1 <= (today - shop["date"]).days <= MAX_AGE_DAYS
        odd = world22 and not low <= shop["22"] / world22 <= high
        if old or odd:
            errors.append(f"Gold in {place.title()}: {shop['name']} left out ({'old' if old else 'unusual'} price {shop['22']})")
        else:
            good.append(shop)
    # Without the world rate there is nothing to compare with, so at least two places must agree.
    if not good or (not world22 and (len(good) < 2 or max(s["22"] for s in good) / min(s["22"] for s in good) > 1.05)):
        return None, errors
    k22 = statistics.median(s["22"] for s in good)
    k24 = [s["24"] for s in good if s["24"]]
    change = {}
    if series and (today - series[-1][0]).days <= MAX_AGE_DAYS:
        change = moves(series[-1][1], series[-1][0], series)
    return {"22": k22, "24": statistics.median(k24) if k24 else None, "pavan": k22 * 8,
            "date": max(s["date"] for s in good).isoformat(), "moves": change,
            "shops": [{**s, "date": s["date"].isoformat()} for s in sorted(good, key=lambda s: s["22"])]}, errors
