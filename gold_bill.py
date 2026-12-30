"""Gold bill calculator: grams x rate + making charge + tax, for two shops side by side.

Everything happens on the phone; nothing typed here is sent or saved.
Tax: Kerala 3% GST on the whole bill, making charge included (GST Council FAQ on gems and jewellery).
Bahrain 10% VAT, the standard rate (only certified gold of 99% or more is zero-rated).
"""
import json

TAX = {"bahrain": 10, "kerala": 3}


def bill_html(gold, rupee):
    """The closed calculator. It stays hidden until its script runs, so it never shows as dead boxes."""
    gold = gold or {}
    data = {"rates": {p: (gold.get(p) or {}).get("22") for p in TAX}, "tax": TAX, "dinar": (rupee or {}).get("inr_per_bhd")}
    shops = ""
    for n, place in ((1, "bahrain"), (2, "bahrain")):
        options = "".join(f'<option value="{p}"{" selected" if p == place else ""}>{p.title()}</option>' for p in TAX)
        shops += (f'<fieldset><legend>Shop {n}</legend>'
                  f'<label>Place<select data-f="place">{options}</select></label>'
                  '<label>Gold rate, 1 g<input data-f="rate" type="text" inputmode="decimal" autocomplete="off"></label>'
                  '<label>Making charge<input data-f="making" type="text" inputmode="decimal" autocomplete="off" placeholder="Ask the shop"></label>'
                  '<label>Charged as<select data-f="unit"><option value="percent">% of gold</option><option value="gram">per gram</option></select></label>'
                  '<label>Tax %<input data-f="tax" type="text" inputmode="decimal" autocomplete="off"></label>'
                  '<dl><div><dt>Gold</dt><dd data-o="gold"></dd></div><div><dt>Making</dt><dd data-o="making"></dd></div>'
                  '<div><dt>Tax</dt><dd data-o="tax"></dd></div></dl>'
                  '<div class="what">Final bill</div><div class="big" data-o="total"></div></fieldset>')
    return (f'<details class="bill" hidden data-gold="{json.dumps(data).replace(chr(34), "&quot;")}"><summary>Gold bill calculator</summary>'
            '<label class="grams">Weight in grams (1 pavan is 8 g)<input data-f="grams" type="text" inputmode="decimal" autocomplete="off" value="8"></label>'
            f'<div class="shops">{shops}</div><p class="verdict" role="status"></p>'
            '<p class="note">Rates are for 22 carat. Tax starts at 10% for Bahrain and 3% for Kerala, on gold and making charge together. '
            'Ask the shop if its price already has the tax; then type 0. Stones and discounts are not counted.</p></details>')


CSS = """
/* Gold bill calculator */
.bill label{display:block;font-size:var(--s1);font-weight:700;margin:0 0 16px}
.bill input,.bill select{display:block;width:100%;min-width:0;height:48px;margin:4px 0 0;padding:0 8px;border:1px solid var(--line);border-radius:12px;background:var(--surface);color:var(--ink);font:inherit;font-size:1rem;font-weight:500}
.bill input::placeholder{color:var(--muted);opacity:1}
.bill input:focus,.bill select:focus{outline:0;border-color:var(--link);box-shadow:0 0 0 3px color-mix(in srgb,var(--link) 25%,transparent)}
.bill input[aria-invalid=true]{border-color:var(--c-gulf)}
.bill .grams{margin-top:8px}
.bill .shops{display:grid;grid-template-columns:repeat(auto-fit,minmax(max(8.5rem,34%),1fr));gap:24px 16px}
.bill fieldset{border:0;margin:0;padding:0;min-width:0}
.bill legend{font-size:var(--s3);font-weight:700;padding:0;margin:0 0 8px}
.bill dl{margin:0 0 8px;font-size:var(--s1);border-top:1px solid var(--line)}
.bill dl div{display:flex;flex-wrap:wrap;justify-content:space-between;gap:0 8px;padding:8px 0;border-bottom:1px solid var(--line)}
.bill dt{color:var(--muted)}.bill dd{margin:0}
.bill .what{font-size:var(--s1);font-weight:700}
.bill .big{font-size:var(--s3);font-weight:800;line-height:1.35}
.bill .verdict{margin:16px 0 8px;font-weight:700}
"""

SCRIPT = """
document.querySelectorAll('.bill').forEach(b=>{
 const d=JSON.parse(b.dataset.gold),shops=[...b.querySelectorAll('fieldset')],grams=b.querySelector('[data-f=grams]'),verdict=b.querySelector('.verdict');
 const f=(s,n)=>s.querySelector(`[data-f=${n}]`),put=(s,n,v)=>s.querySelector(`[data-o=${n}]`).textContent=v;
 // 11,485 is a thousand; 8,5 is eight and a half. Empty gives null, a wrong value gives NaN.
 const num=i=>{let t=i.value.trim().replace(/\\s/g,'');if(/^\\d+,\\d{1,2}$/.test(t))t=t.replace(',','.');t=t.replace(/,/g,'');
  const v=t===''?null:/^(\\d+\\.?\\d*|\\.\\d+)$/.test(t)?+t:NaN;i.setAttribute('aria-invalid',Number.isNaN(v));return v;};
 const cash=(v,p)=>p==='kerala'?'₹'+Math.round(v).toLocaleString('en-IN'):'BHD '+v.toLocaleString('en-US',{minimumFractionDigits:3,maximumFractionDigits:3});
 const start=s=>{const p=f(s,'place').value,r=d.rates[p];f(s,'rate').value=r==null?'':p==='kerala'?r:r.toFixed(3);f(s,'tax').value=d.tax[p];f(s,'making').value='';};
 const work=()=>{
  const g=num(grams),bills=shops.map(s=>{
   const place=f(s,'place').value,rate=num(f(s,'rate')),making=num(f(s,'making')),tax=num(f(s,'tax'));
   if(!(g>0)||!(rate>0)||Number.isNaN(making)||Number.isNaN(tax)){['gold','making','tax','total'].forEach(n=>put(s,n,'–'));return null;}
   const gold=g*rate,make=making===null?0:f(s,'unit').value==='gram'?making*g:gold*making/100,vat=(gold+make)*(tax||0)/100;
   put(s,'gold',cash(gold,place));put(s,'making',making===null?'Not added':cash(make,place));put(s,'tax',cash(vat,place));put(s,'total',cash(gold+make+vat,place));
   return {place,total:gold+make+vat,full:making!==null};
  });
  const [x,y]=bills;
  if(!x||!y){verdict.textContent=g>0?'Check the numbers in both shops.':'Type the weight in grams.';return;}
  if(!x.full||!y.full){verdict.textContent='Type the making charge of both shops to compare them.';return;}
  const mixed=x.place!==y.place;
  if(mixed&&!d.dinar){verdict.textContent='The dinar rate is missing today, so the two places cannot be compared.';return;}
  const same=mixed?'bahrain':x.place,value=q=>q.place===same?q.total:q.total/d.dinar,gap=value(y)-value(x);
  if(cash(Math.abs(gap),same)===cash(0,same)){verdict.textContent='Both bills are the same.';return;}
  verdict.textContent=`Shop ${gap>0?1:2} is ${mixed?'about ':''}${cash(Math.abs(gap),same)} cheaper`+(mixed?`, at ₹${d.dinar.toFixed(2)} for 1 dinar.`:'.');
 };
 shops.forEach(s=>{start(s);f(s,'place').addEventListener('change',()=>start(s));});
 b.addEventListener('input',work);b.addEventListener('change',work);work();b.hidden=false;
});
"""
