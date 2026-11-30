"""Build the always-on static page (site/index.html) from a digest.

  python build_site.py                      # fetch the news now
  python build_site.py --json digest.json   # reuse a digest saved by daily_news.py --json

GitHub Pages serves site/ so the page never sleeps, unlike a free Streamlit app.
"""
import argparse
import json
import os

import news_engine
import news_history
import news_ui

PAGE_CSS = """
body{margin:0;background:var(--bg);font-family:'Schibsted Grotesk',system-ui,-apple-system,'Segoe UI',sans-serif}
main{max-width:720px;margin:0 auto;padding:.9rem 16px 4rem}
.tabs{display:flex;gap:1.4rem;border-bottom:1px solid var(--line);margin-bottom:.5rem}
.tabs button{all:unset;cursor:pointer;padding:.7rem 0;font-size:1.02rem;font-weight:500;color:var(--muted);border-bottom:3px solid transparent;margin-bottom:-1px}
.tabs button[aria-selected="true"]{color:var(--ink);font-weight:700;border-color:var(--ink)}
.tabs button:focus-visible{outline:3px solid var(--official);outline-offset:3px}
[hidden]{display:none!important}
"""

SCRIPT = """
const tabs=[...document.querySelectorAll('.tabs button')],panes=[...document.querySelectorAll('.pane')];
function show(id){tabs.forEach(t=>t.setAttribute('aria-selected',t.dataset.t===id));panes.forEach(p=>p.hidden=p.id!==id);}
tabs.forEach(t=>t.addEventListener('click',()=>{show(t.dataset.t);history.replaceState(null,'','#'+t.dataset.t);}));
show(location.hash==='#today'?'today':'must');
"""


def render(digest, must_know):
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="color-scheme" content="light dark">
<title>Daily News</title>
<style>{news_ui.CSS}{PAGE_CSS}</style></head>
<body><main>
<div class="tabs" role="tablist"><button role="tab" data-t="must" aria-selected="true">Must know</button>
<button role="tab" data-t="today" aria-selected="false">Today</button></div>
<div class="pane" id="must">{news_ui.must_know_html(must_know)}</div>
<div class="pane" id="today" hidden>{news_ui.page_html(digest)}</div>
</main><script>{SCRIPT}</script></body></html>"""


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--json")
    ap.add_argument("--out", default="site")
    args = ap.parse_args()
    if args.json:
        with open(args.json, encoding="utf-8") as fh:
            digest = json.load(fh)
    else:
        digest = news_engine.build_digest()
    os.makedirs(args.out, exist_ok=True)
    with open(os.path.join(args.out, "index.html"), "w", encoding="utf-8") as fh:
        fh.write(render(digest, news_history.must_know_with_today(digest)))
    print(f"wrote {args.out}/index.html ({digest['total_stories']} stories)")
