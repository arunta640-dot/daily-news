"""Live RSS feed audit. Candidate feeds are tested separately and never enter the digest."""
import datetime as dt
import json
from pathlib import Path

import news_config as cfg
import news_engine

# Research candidates only. Keep these separate from cfg.SOURCES until validated.
CANDIDATES = [
    {"name": n, "url": u, "domains": d, "category": "Economy", "tier": "major", **({"keywords": ("gold", "rupee", "nri", "remittance", "repo rate", "income tax", "inflation")} if k else {})}
    for n, u, d, k in [
        ("BusinessLine Gold", "https://www.thehindubusinessline.com/markets/gold/feeder/default.rss", ("thehindubusinessline.com",), 0),
        ("BusinessLine Forex", "https://www.thehindubusinessline.com/markets/forex/feeder/default.rss", ("thehindubusinessline.com",), 0),
        ("BusinessLine Money", "https://www.thehindubusinessline.com/money-and-banking/feeder/default.rss", ("thehindubusinessline.com",), 0),
        ("BusinessLine Commodities", "https://www.thehindubusinessline.com/markets/commodities/feeder/default.rss", ("thehindubusinessline.com",), 1),
        ("Mint Money", "https://www.livemint.com/rss/money", ("livemint.com",), 1),
        ("Mint Markets", "https://www.livemint.com/rss/markets", ("livemint.com",), 1),
        ("ET Commodities", "https://economictimes.indiatimes.com/markets/commodities/rssfeeds/1808152121.cms", ("economictimes.indiatimes.com",), 1),
        ("ET NRI", "https://economictimes.indiatimes.com/nri/rssfeeds/7771250.cms", ("economictimes.indiatimes.com",), 0),
        ("ET Wealth", "https://economictimes.indiatimes.com/wealth/rssfeeds/837555174.cms", ("economictimes.indiatimes.com",), 1),
        ("The Hindu Markets", "https://www.thehindu.com/business/markets/feeder/default.rss", ("thehindu.com",), 1),
        ("The Hindu Economy", "https://www.thehindu.com/business/Economy/feeder/default.rss", ("thehindu.com",), 0),
        ("Gulf News money", "https://gulfnews.com/stories.rss", ("gulfnews.com",), 1),
        ("CNBC Commodities", "https://search.cnbc.com/rs/search/combinedcms/view.xml?partnerId=wrss01&id=10000664", ("cnbc.com",), 1),
        ("Hindustan Times Business", "https://www.hindustantimes.com/feeds/rss/business/rssfeed.xml", ("hindustantimes.com",), 1),
        ("Times of India Business", "https://timesofindia.indiatimes.com/rssfeeds/1898055.cms", ("timesofindia.indiatimes.com",), 1),
    ]]


def audit_sources(sources, now, include_items=False):
    report = []
    for source in sources:
        row = {
            "name": source["name"], "category": source["category"], "url": source["url"],
            "status": "unknown", "fetched": 0, "usable": 0, "off_domain": 0,
            "stale_or_undated": 0, "off_topic": 0, "unwanted": 0,
            "newest_published": None, "error": None,
        }
        if include_items:
            row["matched_items"] = []
        try:
            raw = news_engine._http_get(source["url"], timeout=15)
            entries = news_engine.parse_feed(raw, source)
            row["fetched"] = len(entries)
            stats = {key: 0 for key in (
                "invalid", "off_domain", "stale_or_undated", "off_topic", "unwanted"
            )}
            newest = None
            for entry in entries:
                published = entry.get("published")
                if published and (newest is None or published > newest):
                    newest = published
                accepted = news_engine._accept(entry, source, now, stats)
                if accepted:
                    row["usable"] += 1
                    if include_items:
                        row["matched_items"].append({
                            "title": entry["title"], "url": entry["url"],
                            "summary": entry["summary"],
                            "published": published.isoformat() if published else None,
                        })
            for key in stats:
                row[key] = stats[key]
            row["newest_published"] = newest.isoformat() if newest else None
            if not entries:
                row["status"] = "empty_feed"
            elif row["usable"]:
                row["status"] = "usable"
            elif row["stale_or_undated"] == len(entries):
                row["status"] = "no_fresh_dated_items"
            else:
                row["status"] = "no_usable_items"
        except Exception as exc:
            row["status"] = "fetch_or_parse_error"
            row["error"] = f"{type(exc).__name__}: {exc}"[:240]
        report.append(row)
    return report


def audit(now=None):
    now = now or dt.datetime.now(dt.timezone.utc)
    current = audit_sources(cfg.SOURCES, now)
    candidates = audit_sources(CANDIDATES, now, include_items=True)
    return {
        "checked_at": now.isoformat(),
        "feeds_total": len(current),
        "feeds_usable": sum(r["status"] == "usable" for r in current),
        "feeds_reachable": sum(r["status"] != "fetch_or_parse_error" for r in current),
        "sources": current,
        "candidate_feeds_total": len(candidates),
        "candidate_feeds_usable": sum(r["status"] == "usable" for r in candidates),
        "candidates": candidates,
    }


def _table(lines, rows):
    lines.extend([
        "| Source | Category | Status | Items | Usable | Newest item |",
        "|---|---|---:|---:|---:|---|",
    ])
    for row in rows:
        newest = row["newest_published"] or "—"
        lines.append(
            f"| {row['name']} | {row['category']} | {row['status']} | "
            f"{row['fetched']} | {row['usable']} | {newest} |"
        )
        if row["error"]:
            lines.append(f"\nError for **{row['name']}**: {row['error']}\n")


def main():
    import money
    print("MONEY " + json.dumps(money.build_money()))
    for u in (money.SPOT, money.HISTORY, money.SECOND):
        try:
            print("RAW", u, news_engine._http_get(u)[:500])
        except Exception as e:
            print("RAW", u, e)
    result = audit()
    Path("source_audit.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    lines = [
        "# Daily News — RSS source audit", "",
        f"Checked: {result['checked_at']}", "",
        f"**Configured usable feeds:** {result['feeds_usable']}/{result['feeds_total']}  ",
        f"**Configured reachable and parseable:** {result['feeds_reachable']}/{result['feeds_total']}",
        "", "## Configured feeds", "",
    ]
    _table(lines, result["sources"])
    lines.extend(["", "## Candidate feeds (not added to the live digest)", "",
                  f"**Candidate feeds usable:** {result['candidate_feeds_usable']}/{result['candidate_feeds_total']}", ""])
    _table(lines, result["candidates"])
    for candidate in result["candidates"]:
        if candidate.get("matched_items"):
            lines.extend(["", "### Qualifying stories — " + candidate["name"], ""])
            for item in candidate["matched_items"]:
                published = item["published"] or "Date unavailable"
                lines.append("- [" + item["title"] + "](" + item["url"] + ") — " + published)
                if item["summary"]:
                    lines.append("  " + item["summary"])
    Path("source_audit.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
