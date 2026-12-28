"""Daily news digest -> phone notification (ntfy) or terminal.

  python daily_news.py --print          # show the digest in the terminal
  python daily_news.py                  # push to your phone via ntfy
  python daily_news.py --save           # also keep today's digest for the weekly review

Environment variables: NTFY_TOPIC (required to send), NTFY_SERVER, NTFY_TOKEN, NEWS_APP_URL.
"""
import argparse
import datetime as dt
import json

import learn
import money
import money_cards
import news_engine
import news_history
import notify

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--print", action="store_true")
    ap.add_argument("--save", action="store_true")
    ap.add_argument("--json", help="write the digest to this file")
    ap.add_argument("--from-json", help="use a digest saved earlier instead of fetching the feeds")
    ap.add_argument("--no-notify", action="store_true", help="build and save only, do not push")
    args = ap.parse_args()
    if args.from_json:
        with open(args.from_json, encoding="utf-8") as fh:
            digest = json.load(fh)
    else:
        digest = news_engine.build_digest()
        digest["learn"] = learn.build_learn(picture=digest.get("picture"))
        digest["money"] = money.build_money()
        digest["learn"]["money_card"] = money_cards.for_day((dt.datetime.now(dt.timezone.utc) + dt.timedelta(hours=3)).date())
    if not args.from_json:
        # Shown in the GitHub Actions log, so a broken feed is easy to spot.
        print(f"Sources read: {digest['feeds_ok']} of {digest['feeds_total']}")
        for failed in digest.get("feeds_failed", []):
            print(f"  could not read {failed['name']}: {failed['error']}")
        for problem in digest["learn"]["errors"]:
            print(f"  Learn tab: {problem}")
        for problem in digest["money"]["errors"]:
            print(f"  Money: {problem}")
    if args.json:
        with open(args.json, "w", encoding="utf-8") as fh:
            json.dump(digest, fh, ensure_ascii=False, indent=2)
    if args.save and digest["total_stories"]:
        news_history.save_digest(digest)
    if args.print:
        print(news_engine.to_text(digest))
    elif not args.no_notify:
        local = dt.datetime.now(dt.timezone.utc) + dt.timedelta(hours=3)
        notify.push(f"News Mate {local:%d %b}", money.notification_text(digest.get("money")) + news_engine.to_notification(digest))
