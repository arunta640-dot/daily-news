"""Build the always-on static page (site/index.html) from a digest.

  python build_site.py                      # fetch the news now
  python build_site.py --json digest.json   # reuse a digest saved by daily_news.py --json

GitHub Pages serves site/ so the page never sleeps, unlike a free Streamlit app.
"""
import argparse
import json
import os

import learn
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
function show(id){tabs.forEach(t=>t.setAttribute('aria-selected',String(t.dataset.t===id)));panes.forEach(p=>p.hidden=p.id!==id);}
tabs.forEach(t=>t.addEventListener('click',()=>{show(t.dataset.t);history.replaceState(null,'','#'+t.dataset.t);}));
function setupSearch(pane){
 const input=pane.querySelector('.story-search'),chips=[...pane.querySelectorAll('.filter-chip')],empty=pane.querySelector('.no-results');
 if(!input)return;
 let category='all';
 function apply(){
  const q=input.value.trim().toLocaleLowerCase();
  const cards=[...pane.querySelectorAll('.searchable-story')];
  cards.forEach(card=>{
   const text=card.textContent.toLocaleLowerCase();
   const matchText=!q||text.includes(q);
   const matchCat=category==='all'||card.dataset.category===category;
   card.hidden=!(matchText&&matchCat);
  });
  pane.querySelectorAll('.sec').forEach(section=>{
   section.hidden=!section.querySelector('.searchable-story:not([hidden])');
  });
  pane.querySelectorAll('.archive-day').forEach(day=>{
   day.hidden=!day.querySelector('.searchable-story:not([hidden])');
  });
  pane.querySelectorAll('.archive-date-chip').forEach(chip=>{
   const target=pane.querySelector('#'+CSS.escape(chip.dataset.dateTarget));
   chip.hidden=!target||target.hidden;
  });
  if(empty)empty.hidden=!cards.length||cards.some(card=>!card.hidden);
 }
 input.addEventListener('input',apply);
 chips.forEach(chip=>chip.addEventListener('click',()=>{
  category=chip.dataset.filter;
  chips.forEach(c=>c.setAttribute('aria-pressed',String(c===chip)));
  apply();
 }));
}
panes.forEach(setupSearch);
document.querySelectorAll('.archive-date-chip').forEach(chip=>chip.addEventListener('click',()=>{
 const target=document.getElementById(chip.dataset.dateTarget);
 if(target)target.scrollIntoView({behavior:'smooth',block:'start'});
}));
show(['today','learn','archive'].includes(location.hash.slice(1))?location.hash.slice(1):'must');
window.scrollTo(0,0);addEventListener('load',()=>window.scrollTo(0,0));
"""


def render(digest, must_know, archive_history=None):
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="color-scheme" content="light dark">
<meta name="theme-color" content="#f3f1ec" media="(prefers-color-scheme: light)">
<meta name="theme-color" content="#0e1217" media="(prefers-color-scheme: dark)">
<title>Daily News</title>
<style>{news_ui.CSS}{PAGE_CSS}</style></head>
<body><main>
<div class="tabs" role="tablist" aria-label="News sections"><button role="tab" data-t="must" aria-selected="true">Must know</button>
<button role="tab" data-t="today" aria-selected="false">Today</button>
<button role="tab" data-t="learn" aria-selected="false">Learn</button>
<button role="tab" data-t="archive" aria-selected="false">Archive</button></div>
<div class="pane" id="must">{news_ui.must_know_html(must_know)}</div>
<div class="pane" id="today" hidden>{news_ui.page_html(digest)}</div>
<div class="pane" id="learn" hidden>{news_ui.learn_html(digest.get("learn"))}</div>
<div class="pane" id="archive" hidden>{news_ui.archive_html(archive_history or [])}</div>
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
        digest["learn"] = learn.build_learn(picture=digest.get("picture"))
    os.makedirs(args.out, exist_ok=True)
    archive_history = news_history.load_days(days=30)
    today = digest["generated_at"][:10]
    if digest["sections"] and today not in {day["date"] for day in archive_history}:
        archive_history.append({"date": today, "sections": digest["sections"]})
    with open(os.path.join(args.out, "index.html"), "w", encoding="utf-8") as fh:
        fh.write(render(digest, news_history.must_know_with_today(digest), archive_history))
    print(f"wrote {args.out}/index.html ({digest['total_stories']} stories)")
