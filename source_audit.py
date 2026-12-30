import re,html,urllib.request,news_engine as ne
def get(u):
    return urllib.request.urlopen(urllib.request.Request(u,headers={"User-Agent":ne.UA,"Accept":"text/html,*/*"}),timeout=20).read().decode("utf-8","replace")
for n,u in {"grb_jew":"https://goldratebahrain.com/jeweller-gold-rates-bahrain/","grb":"https://goldratebahrain.com/","bgp":"https://www.bahraingoldprice.com/","malabar":"https://www.malabargoldanddiamonds.com/bh/goldprice","kg_gulf":"https://keralagoldrates.in/gulf-gold-rates.html","devji":"https://www.devjigroup.com/","gulfnews":"https://gulfnews.com/gold-forex/bahrain-gold-prices"}.items():
    try:
        s=get(u);t=re.sub(r"<(script|style)\b.*?</\1>"," ",s,flags=re.S|re.I);t=re.sub(r"\s+"," ",html.unescape(re.sub(r"<[^>]+>"," ",t)))
        print("T",n,"OK",len(s),"TEXT",len(t))
        for m in list(re.finditer(r"22 ?(?:k|ct|carat|karat)",t,re.I))[:4]: print("T",n,"..",t[max(0,m.start()-130):m.end()+130])
        if n=="gulfnews": print("T",n,"FULL",t[1100:1750])
        for m in list(re.finditer(r"jo[yi]al|malabar",t,re.I))[:3]: print("T",n,"SHOP",t[max(0,m.start()-40):m.end()+160])
        for m in list(re.finditer(r"updated",t,re.I))[:1]: print("T",n,"UPD",t[m.start():m.end()+60])
        raw=[s[max(0,m.start()-80):m.end()+80].replace("\n"," ") for m in re.finditer(r"41[.,]\d|11,?[56]\d\d\b",s)][:3]
        print("T",n,"RAW",raw)
    except Exception as e: print("T",n,"ERR",type(e).__name__,e)
    try:
        r=get("/".join(u.split("/")[:3])+"/robots.txt");i=r.lower().find("user-agent: *");print("T",n,"ROBOTS",r[max(i,0):max(i,0)+350].replace("\n"," | "))
    except Exception as e: print("T",n,"ROBOTS ERR",e)
open("source_audit.json","w").write("{}");open("source_audit.md","w").write("t\n")
