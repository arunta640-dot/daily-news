"""Build the always-on static page (site/index.html) from a digest.

  python build_site.py                      # fetch the news now
  python build_site.py --json digest.json   # reuse a digest saved by daily_news.py --json

GitHub Pages serves site/ so the page never sleeps, unlike a free Streamlit app.
"""
import argparse
import datetime as dt
import json
import os
import shutil

import gold_bill
import learn
import money
import money_cards
import news_engine
import news_history
import news_ui

APP_NAME = "News Mate"
ASSETS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets")

PAGE_CSS = """
/* Dawn: one soft gradient behind the heading. Glass: only the tab bar, where the news slides behind it. */
:root{--dawn1:#ffd49a;--dawn2:#f9cdbd;--glass:rgba(255,255,255,.9);--edge:rgba(255,255,255,.9);--drop:0 8px 32px rgba(70,45,20,.18)}
@media(prefers-color-scheme:dark){:root{--dawn1:#4b3040;--dawn2:#2c2a48;--glass:rgba(27,34,44,.9);--edge:rgba(255,255,255,.14);--drop:0 8px 32px rgba(0,0,0,.5)}}
html{background:var(--bg)}
body{margin:0;background:linear-gradient(180deg,transparent 0,var(--bg) 100%) 0 0/100% 420px no-repeat,linear-gradient(100deg,var(--dawn2),var(--dawn1)) 0 0/100% 420px no-repeat,var(--bg);color:var(--ink);font-family:'Schibsted Grotesk',system-ui,-apple-system,'Segoe UI',sans-serif;-webkit-text-size-adjust:100%}
main{max-width:1080px;margin:0 auto;padding:env(safe-area-inset-top) 16px calc(112px + env(safe-area-inset-bottom))}
.bar{display:flex;align-items:center;height:56px}
.brand{display:flex;align-items:center;gap:8px;font-size:var(--s3);font-weight:800;letter-spacing:-.02em}
.brand img{display:block;width:32px;height:32px}
.find{all:unset;box-sizing:border-box;cursor:pointer;margin:0 -8px 0 auto;width:40px;height:40px;display:grid;place-items:center;border-radius:12px;-webkit-tap-highlight-color:transparent}
.find[aria-expanded="true"]{background:var(--ink);color:var(--bg)}
svg.i{width:24px;height:24px;fill:none;stroke:currentColor;stroke-width:2;stroke-linecap:round;stroke-linejoin:round}
body:not(.finding) .toolbar label{display:none}
.tabs{position:fixed;z-index:20;left:16px;right:16px;bottom:calc(16px + env(safe-area-inset-bottom));max-width:480px;margin:0 auto;border-radius:24px;box-shadow:var(--drop);display:grid;grid-template-columns:repeat(4,1fr);background:var(--glass);-webkit-backdrop-filter:blur(20px) saturate(1.6);backdrop-filter:blur(20px) saturate(1.6);border:1px solid var(--edge);padding:0 8px}
@supports not ((backdrop-filter:blur(1px)) or (-webkit-backdrop-filter:blur(1px))){.tabs{background:var(--surface)}}
@media(prefers-reduced-transparency:reduce){.tabs{background:var(--surface);-webkit-backdrop-filter:none;backdrop-filter:none}}
.tabs button{all:unset;box-sizing:border-box;cursor:pointer;height:64px;color:var(--ink);display:flex;flex-direction:column;align-items:center;justify-content:center;gap:4px;font-size:var(--s1);line-height:1;font-weight:500;white-space:nowrap;-webkit-tap-highlight-color:transparent;transition:color .15s}
.tabs button svg{transition:transform .2s}
.tabs button[aria-selected="true"]{color:var(--ink);font-weight:700}
.tabs button[aria-selected="true"] svg{fill:var(--sun);color:var(--ink);transform:translateY(-1px)}
@media(prefers-color-scheme:dark){.tabs button[aria-selected="true"] svg{fill:none;color:var(--sun)}}
.tabs button:active svg{transform:scale(.9)}
.tabs button:focus-visible,.find:focus-visible{outline:3px solid var(--link);outline-offset:-3px;border-radius:12px}
@media(min-width:960px){main{padding:0 32px 64px;position:relative}.bar{height:72px}
.tabs{position:absolute;bottom:auto;left:auto;right:88px;margin:0;max-width:none;border-radius:16px;box-shadow:none;padding:4px;top:11px;display:flex;gap:4px}
.tabs button{flex-direction:row;height:40px;padding:0 16px;gap:8px;font-size:var(--s2)}
.tabs button[aria-selected="true"]{background:var(--surface);border-radius:12px}}
@media(prefers-reduced-motion:reduce){*{transition:none!important;scroll-behavior:auto!important}}
[hidden]{display:none!important}
"""

SCRIPT = """
const tabs=[...document.querySelectorAll('.tabs button')],panes=[...document.querySelectorAll('.pane')];
if('scrollRestoration' in history)history.scrollRestoration='manual';
const find=document.querySelector('.find');
function show(id){find.hidden=id==='learn';tabs.forEach(t=>t.setAttribute('aria-selected',String(t.dataset.t===id)));panes.forEach(p=>p.hidden=p.id!=='pane-'+id);}
tabs.forEach(t=>t.addEventListener('click',()=>{show(t.dataset.t);history.replaceState(null,'','#'+t.dataset.t);window.scrollTo(0,0);}));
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
   const rates=section.querySelector('.rates');
   if(rates)rates.hidden=!!q||!(category==='all'||category==='Money');
   section.hidden=!section.querySelector('.searchable-story:not([hidden])')&&!(rates&&!rates.hidden);
  });
  pane.querySelectorAll('.archive-group').forEach(group=>{
   group.hidden=!group.querySelector('.searchable-story:not([hidden])');
  });
  pane.querySelectorAll('.archive-day').forEach(day=>{
   day.hidden=!day.querySelector('.searchable-story:not([hidden])');
  });
  pane.querySelectorAll('.archive-date-chip').forEach(chip=>{
   const target=pane.querySelector('#'+CSS.escape(chip.dataset.dateTarget));
   chip.hidden=!target||target.hidden;
  });
  if(empty)empty.hidden=!cards.length||cards.some(card=>!card.hidden)||!!pane.querySelector('.rates:not([hidden])');
 }
 input.addEventListener('input',apply);
 pane.clearSearch=()=>{input.value='';apply();};
 chips.forEach(chip=>chip.addEventListener('click',()=>{
  category=chip.dataset.filter;
  chips.forEach(c=>c.setAttribute('aria-pressed',String(c===chip)));
  apply();
 }));
}
panes.forEach(setupSearch);
find.addEventListener('click',()=>{
 const on=document.body.classList.toggle('finding');
 find.setAttribute('aria-expanded',String(on));find.setAttribute('aria-label',on?'Close search':'Search');
 if(on){window.scrollTo(0,0);panes.find(p=>!p.hidden).querySelector('.story-search')?.focus();}
 else panes.forEach(p=>p.clearSearch&&p.clearSearch());
});
function times(){document.querySelectorAll('time').forEach(t=>{
 const m=Math.max(1,Math.floor((Date.now()-new Date(t.dateTime))/6e4)),h=Math.floor(m/60);
 if(Number.isFinite(m))t.textContent=m<60?m+' min ago':h<24?h+' h ago':Math.floor(h/24)+' d ago';
});}
times();
document.addEventListener('visibilitychange',()=>{if(!document.hidden)times();});
document.querySelectorAll('.pic').forEach(i=>{const gone=()=>i.remove();i.addEventListener('error',gone);if(i.complete&&i.currentSrc&&!i.naturalWidth)gone();});
if('serviceWorker' in navigator&&location.protocol==='https:')navigator.serviceWorker.register('sw.js').catch(()=>{});
document.querySelectorAll('.archive-date-chip').forEach(chip=>chip.addEventListener('click',()=>{
 const target=document.getElementById(chip.dataset.dateTarget);
 if(target)target.scrollIntoView({block:'start'});
}));
show(['today','learn','archive'].includes(location.hash.slice(1))?location.hash.slice(1):'must');
window.scrollTo(0,0);addEventListener('load',()=>window.scrollTo(0,0));
"""


ICONS = {
    "must": '<path d="M12 3.5l2.6 5.4 5.9.8-4.3 4.1 1 5.9L12 16.9l-5.2 2.8 1-5.9L3.5 9.700l5.9-.8z"/>',
    "today": '<path d="M7 17a5 5 0 0 1 10 0z"/><path d="M3 17h18M7 21h10M12 5v3M4.900 9.900l1.800 1.500M19.100 9.900l-1.800 1.500"/>',
    "learn": '<path d="M12 6.500C10 5 7 4.500 3.500 4.500v13.500c3.500 0 6.500.500 8.500 2 2-1.500 5-2 8.500-2V4.500C17 4.500 14 5 12 6.500z"/><path d="M12 6.500V20"/>',
    "archive": '<rect x="4" y="5" width="16" height="15.500" rx="3"/><path d="M4 10h16M8.500 3v4M15.500 3v4"/>',
    "find": '<circle cx="11" cy="11" r="6.500"/><path d="M16 16l4.500 4.500"/>',
}


def _icon(name):
    return f'<svg class="i" viewBox="0 0 24 24" aria-hidden="true">{ICONS[name]}</svg>'


def render(digest, must_know, archive_history=None):
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<meta name="color-scheme" content="light dark">
<meta name="theme-color" content="#fcd1ab" media="(prefers-color-scheme: light)">
<meta name="theme-color" content="#3c2d44" media="(prefers-color-scheme: dark)">
<title>{APP_NAME}: daily news</title>
<link rel="manifest" href="manifest.webmanifest">
<link rel="icon" type="image/png" href="icon-192.png">
<link rel="apple-touch-icon" href="apple-touch-icon.png">
<meta name="apple-mobile-web-app-title" content="{APP_NAME}">
<meta name="mobile-web-app-capable" content="yes">
<style>{news_ui.CSS}{gold_bill.CSS}{PAGE_CSS}</style></head>
<body><main>
<header class="bar"><div class="brand"><img src="icon-192.png" alt="" width="32" height="32">{APP_NAME}</div>
<button class="find" type="button" aria-label="Search" aria-expanded="false">{_icon("find")}</button></header>
<div class="tabs" role="tablist" aria-label="News sections"><button role="tab" data-t="must" aria-selected="true">{_icon("must")}Must know</button>
<button role="tab" data-t="today" aria-selected="false">{_icon("today")}Today</button>
<button role="tab" data-t="learn" aria-selected="false">{_icon("learn")}Learn</button>
<button role="tab" data-t="archive" aria-selected="false">{_icon("archive")}Archive</button></div>
<div class="pane" id="pane-must">{news_ui.must_know_html(must_know)}</div>
<div class="pane" id="pane-today" hidden>{news_ui.page_html(digest)}</div>
<div class="pane" id="pane-learn" hidden>{news_ui.learn_html(digest.get("learn"))}</div>
<div class="pane" id="pane-archive" hidden>{news_ui.archive_html(archive_history or [])}</div>
</main><script>{SCRIPT}{gold_bill.SCRIPT}</script></body></html>"""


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
        digest["money"] = money.build_money()
        digest["learn"]["money_card"] = money_cards.for_day((dt.datetime.now(dt.timezone.utc) + dt.timedelta(hours=3)).date())
    os.makedirs(args.out, exist_ok=True)
    shutil.copytree(ASSETS, args.out, dirs_exist_ok=True)  # app icons, manifest and offline support
    archive_history = news_history.load_days(days=30)
    today = digest["generated_at"][:10]
    if digest["sections"] and today not in {day["date"] for day in archive_history}:
        archive_history.append({"date": today, "sections": digest["sections"]})
    with open(os.path.join(args.out, "index.html"), "w", encoding="utf-8") as fh:
        fh.write(render(digest, news_history.must_know_with_today(digest), archive_history))
    print(f"wrote {args.out}/index.html ({digest['total_stories']} stories)")
