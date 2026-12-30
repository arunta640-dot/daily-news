"""Money facts for the Today tab: the gold rate and the rupee rate, and how they moved.

Facts only. Nothing here predicts a price or tells anyone to buy or sell.
  * Shop gold rates in Bahrain and Kerala: see gold_shops.py. Never converted from one country to the other.
  * World gold rate, for comparison: international rate from xaus.com, shown only when two gold-backed tokens (PAX Gold
    and Tether Gold), which trade on other markets, are close to it.
  * Rupee: European Central Bank reference rates from frankfurter.dev.
  * Nifty 50: the closing value from the National Stock Exchange of India's own daily file.
  * Dinar: the Bahraini dinar is fixed at 0.376 to 1 US dollar.
Each part is optional: if a source cannot be read or looks wrong, that part is left out.
"""
import csv
import datetime as dt
import io
import json

import gold_shops
import news_engine

SPOT = "https://xaus.com/api/v1/spot?compact=1"
HISTORY = "https://xaus.com/api/v1/history?days=90&compact=1"
RUPEE = "https://api.frankfurter.dev/v1/{start}..?base=USD&symbols=INR"
NIFTY = "https://archives.nseindia.com/content/indices/ind_close_all_{day:%d%m%Y}.csv"

GRAMS_PER_OUNCE = 31.1034768
BHD_PER_USD = 0.376
MAX_DIFFERENCE = 0.03    # the gold rate must be within 3% of the tokens backed by real gold
MAX_AGE_HOURS = 96       # covers a long weekend, when the gold market is closed


def _json(url, fetch):
    return json.loads(fetch(url))


def _time(value):
    parsed = dt.datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    return parsed if parsed.tzinfo else parsed.replace(tzinfo=dt.timezone.utc)


def _on_or_before(series, day):
    """Latest (date, value) not after `day`, at most 6 days older, so holidays are bridged."""
    found = [(d, v) for d, v in series if d <= day and (day - d).days <= 6]
    return max(found) if found else None


def _moves(now_value, today, series):
    """Percent change since the last earlier trading day, a week ago and a month ago."""
    out = {}
    for name, days in (("day", 1), ("week", 7), ("month", 30)):
        old = _on_or_before(series, today - dt.timedelta(days=days))
        out[name] = {"pct": round((now_value / old[1] - 1) * 100, 2), "since": old[0].isoformat()} if old else None
    return out


def gold_usd(now, fetch):
    """{'usd_oz', 'as_of', 'moves'}; raises when the rate cannot be trusted."""
    spot = _json(SPOT, fetch)
    price, as_of = float(spot["spot_usd_oz"]), _time(spot.get("price_as_of") or spot["updated_at"])
    if spot.get("stale") or now - as_of > dt.timedelta(hours=MAX_AGE_HOURS):
        raise ValueError("gold rate is old")
    tokens = [float(spot[k]) for k in ("paxg_usd", "xaut_usd") if spot.get(k)]
    if price <= 0 or not tokens or min(abs(price / t - 1) for t in tokens) > MAX_DIFFERENCE:
        raise ValueError(f"gold rate not confirmed ({price:.0f}, tokens {tokens})")
    series = [(dt.date.fromisoformat(str(p["d"])[:10]), float(p["c"])) for p in _json(HISTORY, fetch)["points"]]
    return {"usd_oz": price, "as_of": as_of.isoformat(), "moves": _moves(price, as_of.date(), series)}


def rupee_per_usd(now, fetch):
    start = (now - dt.timedelta(days=45)).date().isoformat()
    rates = _json(RUPEE.format(start=start), fetch)["rates"]
    series = sorted((dt.date.fromisoformat(d), float(r["INR"])) for d, r in rates.items())
    day, value = series[-1]
    if (now.date() - day).days > 7 or not 40 < value < 250:
        raise ValueError("rupee rate is old or looks wrong")
    return {"inr": value, "date": day.isoformat(), "moves": _moves(value, day, series)}


def _nifty_close(day, fetch):
    """(date, close) from the exchange's file for `day` or up to 7 days before it (weekends, holidays)."""
    for back in range(8):
        wanted = day - dt.timedelta(days=back)
        if wanted.weekday() > 4:
            continue
        try:
            raw = fetch(NIFTY.format(day=wanted)).decode("utf-8", errors="replace")
        except Exception:
            continue  # no file on a holiday, or not published yet
        for row in csv.DictReader(io.StringIO(raw)):
            if (row.get("Index Name") or "").strip().lower() == "nifty 50":
                date = dt.datetime.strptime(row["Index Date"].strip(), "%d-%m-%Y").date()
                value = float(row["Closing Index Value"])
                if date == wanted and value > 0:
                    return date, value
    return None


def nifty(now, fetch):
    india = (now + dt.timedelta(hours=5, minutes=30)).date()
    last = _nifty_close(india, fetch)
    if not last:
        raise ValueError("no closing value in the last week")
    day, value = last
    moves = {}
    for name, days in (("day", 1), ("week", 7), ("month", 30)):
        old = _nifty_close(day - dt.timedelta(days=days), fetch)
        moves[name] = {"pct": round((value / old[1] - 1) * 100, 2), "since": old[0].isoformat()} if old else None
    if moves["day"] and abs(moves["day"]["pct"]) > 20:
        raise ValueError("Nifty value looks wrong")
    return {"value": value, "date": day.isoformat(), "moves": moves}


def build_money(now=None, fetch=news_engine._http_get):
    """Never raises: a broken source just leaves its part out."""
    now = now or dt.datetime.now(dt.timezone.utc)
    money = {"gold": None, "rupee": None, "nifty": None, "errors": []}
    try:
        r = rupee_per_usd(now, fetch)
        money["rupee"] = {"inr_per_bhd": round(r["inr"] / BHD_PER_USD, 2), "date": r["date"], "moves": r["moves"]}
    except Exception as exc:
        r = None
        money["errors"].append(f"Rupee rate: {type(exc).__name__}: {exc}"[:160])
    world = None
    try:
        g = gold_usd(now, fetch)
        gram22 = g["usd_oz"] / GRAMS_PER_OUNCE * 22 / 24
        world = {"bhd": round(gram22 * BHD_PER_USD, 3), "inr": round(gram22 * r["inr"]) if r else None, "moves": g["moves"]}
    except Exception as exc:
        money["errors"].append(f"World gold rate: {type(exc).__name__}: {exc}"[:160])
    today = (now + dt.timedelta(hours=3)).date()
    settled = (now - dt.timedelta(hours=4)).date()  # shops set the new rate from about 07:00 Bahrain time
    gold = {"world": world}
    for place, unit in (("bahrain", "bhd"), ("kerala", "inr")):
        gold[place], errors = gold_shops.read_place(place, today, fetch, _moves, (world or {}).get(unit), settled)
        money["errors"] += errors
    money["gold"] = gold if gold["bahrain"] or gold["kerala"] else None
    try:
        money["nifty"] = nifty(now, fetch)
    except Exception as exc:
        money["errors"].append(f"Nifty: {type(exc).__name__}: {exc}"[:160])
    return money


def notification_text(money):
    """A few short lines for the top of the morning notification; empty when no rate could be read."""
    def move(m):
        day = (m or {}).get("day")
        if not day:
            return ""
        if abs(day["pct"]) < 0.05:
            return ", no change"
        return f", {'up' if day['pct'] > 0 else 'down'} {abs(day['pct']):.1f}%"
    gold, rupee = (money or {}).get("gold"), (money or {}).get("rupee")
    lines = []
    if gold and gold["bahrain"]:
        lines.append(f"BAHRAIN GOLD 22 carat, 1 g: BHD {gold['bahrain']['22']:.3f}{move(gold['bahrain']['moves'])}")
    if gold and gold["kerala"]:
        lines.append(f"KERALA GOLD 22 carat, 1 g: ₹{gold['kerala']['22']:,.0f}{move(gold['kerala']['moves'])}")
    if rupee:
        lines.append(f"1 DINAR: ₹{rupee['inr_per_bhd']:.2f}{move(rupee['moves'])}")
    share = (money or {}).get("nifty")
    if share:
        lines.append(f"NIFTY 50: {share['value']:,.2f}{move(share['moves'])}")
    return "\n".join(lines) + "\n\n" if lines else ""
