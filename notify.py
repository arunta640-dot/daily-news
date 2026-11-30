"""Push a notification to your phone through ntfy (https://ntfy.sh).

  python notify.py            # send a short test notification (use it to check your setup)

Set NTFY_REQUIRED=1 (the workflows do) to make a missing topic or a failed send stop the run with a red X,
instead of passing silently.
"""
import os
import sys
import time
import urllib.error
import urllib.request


def push(title, body, click=None, tags="newspaper", attempts=3):
    """Send `body` to your ntfy topic. Returns False (and prints the text) if NTFY_TOPIC is not set."""
    topic = os.environ.get("NTFY_TOPIC", "").strip()
    required = os.environ.get("NTFY_REQUIRED", "").strip() == "1"
    if not topic:
        if required:
            raise SystemExit("NTFY_TOPIC is empty. Add it under Settings > Secrets and variables > Actions "
                             "(a repository secret, exact name NTFY_TOPIC).")
        print(title + "\n\n" + body + "\n\n(NTFY_TOPIC not set: printed instead of sent.)")
        return False
    server = os.environ.get("NTFY_SERVER", "").strip().rstrip("/") or "https://ntfy.sh"
    headers = {"Title": title.encode("ascii", "ignore").decode(), "Tags": tags, "Priority": "default",
               "User-Agent": "daily-news/1.0 (+github-actions)"}
    click = click or os.environ.get("NEWS_APP_URL", "").strip()
    if click:
        headers["Click"] = click
    if os.environ.get("NTFY_TOKEN", "").strip():
        headers["Authorization"] = "Bearer " + os.environ["NTFY_TOKEN"].strip()
    last = None
    for attempt in range(1, attempts + 1):
        req = urllib.request.Request(f"{server}/{topic}", data=body.encode("utf-8"), headers=headers, method="POST")
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                print(f"ntfy: HTTP {resp.status} (attempt {attempt}) to {server}, topic length {len(topic)}")
                return True
        except urllib.error.HTTPError as err:
            last = f"HTTP {err.code} {err.reason}: {err.read()[:200]!r}"
        except (urllib.error.URLError, OSError) as err:
            last = repr(err)
        print(f"ntfy attempt {attempt} failed: {last}")
        if attempt < attempts:
            time.sleep(5 * attempt)
    if required:
        raise SystemExit(f"ntfy could not deliver the notification: {last}")
    return False


if __name__ == "__main__":
    ok = push("Daily News test", "If you can read this on your phone, notifications work.")
    sys.exit(0 if ok else 1)
