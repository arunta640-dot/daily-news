"""Live RSS feed audit. Does not change the daily digest or send notifications."""
import datetime as dt
import json
from pathlib import Path

import news_config as cfg
import news_engine


def audit(now=None):
    now = now or dt.datetime.now(dt.timezone.utc)
    report = []
    for source in cfg.SOURCES:
        row = {
            "name": source["name"],
            "category": source["category"],
            "url": source["url"],
            "status": "unknown",
            "fetched": 0,
            "usable": 0,
            "off_domain": 0,
            "stale_or_undated": 0,
            "off_topic": 0,
            "unwanted": 0,
            "newest_published": None,
            "error": None,
        }
        try:
            raw = news_engine._http_get(source["url"], timeout=15)
            entries = news_engine.parse_feed(raw, source)
            row["fetched"] = len(entries)
            stats = {key: 0 for key in (
                "invalid", "off_domain", "stale_or_undated",
                "off_topic", "unwanted"
            )}
            newest = None
            for entry in entries:
                published = entry.get("published")
                if published and (newest is None or published > newest):
                    newest = published
                if news_engine._accept(entry, source, now, stats):
                    row["usable"] += 1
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
    return {
        "checked_at": now.isoformat(),
        "feeds_total": len(report),
        "feeds_usable": sum(r["status"] == "usable" for r in report),
        "feeds_reachable": sum(r["status"] not in ("fetch_or_parse_error",) for r in report),
        "sources": report,
    }


def main():
    result = audit()
    Path("source_audit.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    lines = [
        "# Daily News — RSS source audit",
        "",
        f"Checked: {result['checked_at']}",
        "",
        f"**Usable feeds:** {result['feeds_usable']}/{result['feeds_total']}  ",
        f"**Reachable and parseable:** {result['feeds_reachable']}/{result['feeds_total']}",
        "",
        "| Source | Category | Status | Items | Usable | Newest item |",
        "|---|---|---:|---:|---:|---|",
    ]
    for row in result["sources"]:
        newest = row["newest_published"] or "—"
        lines.append(
            f"| {row['name']} | {row['category']} | {row['status']} | "
            f"{row['fetched']} | {row['usable']} | {newest} |"
        )
        if row["error"]:
            lines.append(f"\nError for **{row['name']}**: {row['error']}\n")
    Path("source_audit.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
