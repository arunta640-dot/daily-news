"""Settings for the Daily News engine. Edit this file to change what you see.

Rules of the engine (see news_engine.py):
  * Only feeds listed in SOURCES are read. A story is accepted only if its link
    points to that source's own domain(s) (no redirects or aggregator junk).
  * Headlines are shown exactly as published, with the outlet's own summary.
    No AI rewriting, so nothing can be "invented" by the engine.
  * A story must be reported by at least MIN_PUBLISHERS different outlets,
    unless it comes from an official source or its category is relaxed below.
"""

# tier: "official" = government / international body (primary source)
#       "major"    = large established newsroom
#       "regional" = established local outlet
# NOTE: feed URLs are public RSS endpoints that outlets can change at any time.
# The app's Sources panel shows which feeds worked on the last run.
SOURCES = [
    # ---- World
    {"name": "BBC News", "url": "https://feeds.bbci.co.uk/news/world/rss.xml",
     "domains": ("bbc.co.uk", "bbc.com"), "category": "World", "tier": "major"},
    {"name": "The Guardian", "url": "https://www.theguardian.com/world/rss",
     "domains": ("theguardian.com",), "category": "World", "tier": "major"},
    {"name": "Al Jazeera", "url": "https://www.aljazeera.com/xml/rss/all.xml",
     "domains": ("aljazeera.com",), "category": "World", "tier": "major"},
    {"name": "Deutsche Welle", "url": "https://rss.dw.com/rdf/rss-en-all",
     "domains": ("dw.com",), "category": "World", "tier": "major"},
    {"name": "NPR", "url": "https://feeds.npr.org/1004/rss.xml",
     "domains": ("npr.org",), "category": "World", "tier": "major"},

    # ---- India
    {"name": "The Hindu", "url": "https://www.thehindu.com/news/national/feeder/default.rss",
     "domains": ("thehindu.com",), "category": "India", "tier": "major"},
    {"name": "Hindustan Times", "url": "https://www.hindustantimes.com/feeds/rss/india-news/rssfeed.xml",
     "domains": ("hindustantimes.com",), "category": "India", "tier": "major"},
    {"name": "Times of India", "url": "https://timesofindia.indiatimes.com/rssfeeds/-2128936835.cms",
     "domains": ("timesofindia.indiatimes.com", "indiatimes.com"), "category": "India", "tier": "major"},
    # Indian Express, its Explained feed and PIB answer GitHub's servers with "403 Forbidden"
    # (checked 21 Dec 2026), so they are not listed. PIB's feed also has no dates.

    # ---- Kerala (local news from established newsrooms; one outlet is enough here)
    {"name": "The Hindu Kerala", "url": "https://www.thehindu.com/news/national/kerala/feeder/default.rss",
     "domains": ("thehindu.com",), "category": "Kerala", "tier": "major"},
    {"name": "New Indian Express Kerala",
     "url": "https://www.newindianexpress.com/api/v1/collections/kerala-states.rss?getXmlFeed=true&id=178",
     "domains": ("newindianexpress.com",), "category": "Kerala", "tier": "major"},

    # ---- Bahrain & Gulf (verify these feeds in the Sources panel; local outlets change URLs often)
    {"name": "Al Jazeera (Gulf)", "url": "https://www.aljazeera.com/xml/rss/all.xml",
     "domains": ("aljazeera.com",), "category": "Gulf", "tier": "major",
     "keywords": ("bahrain", "manama", "gulf", "gcc", "saudi", "uae", "emirates", "qatar", "kuwait", "oman")},
    {"name": "Gulf News", "url": "https://gulfnews.com/stories.rss",
     "domains": ("gulfnews.com",), "category": "Gulf", "tier": "major",
     # Its feed also carries sport, restaurant and paid company posts; those stay out of Gulf news.
     "skip_urls": ("/sport/", "/friday/", "/gn-focus/", "/company-news/", "-partner/"),
     "keywords": ("bahrain", "manama", "gulf", "gcc", "saudi", "uae", "emirates", "qatar", "kuwait", "oman")},
    # Gulf Daily News (gdnonline.com) removed its RSS feed, and Daily Tribune (newsofbahrain.com)
    # answers GitHub's servers with "403 Forbidden" (checked 21 Dec 2026), so neither is listed.
    # Bahrain News Agency (bna.bh) is not listed: its site now shows a "confirm you are human"
    # check before every page, so an automatic reader like this one cannot read its feed.
    {"name": "Biz Bahrain", "url": "https://bizbahrain.com/feed",
     "domains": ("bizbahrain.com",), "category": "Bahrain", "tier": "regional",
     "keywords": ("bahrain", "manama", "benefitpay", "benefit", "rcsi bahrain", "edamah", "bibf")},
    {"name": "Al-Bilad", "url": "https://albiladpress.com/rss",
     "domains": ("albiladpress.com",), "category": "Bahrain", "tier": "regional",
     "keywords": ("البحرين", "المنامة", "بحريني", "البحرينية", "bahrain", "manama")},
    {"name": "BBC Middle East", "url": "https://feeds.bbci.co.uk/news/world/middle_east/rss.xml",
     "domains": ("bbc.co.uk", "bbc.com"), "category": "Gulf", "tier": "major",
     "keywords": ("bahrain", "manama", "gulf", "gcc", "saudi", "uae", "emirates", "qatar", "kuwait", "oman")},

    # ---- Money: gold, rupee and personal money news (checked on GitHub's servers, 28 Dec 2026)
    {"name": "BusinessLine Gold", "url": "https://www.thehindubusinessline.com/markets/gold/feeder/default.rss",
     "domains": ("thehindubusinessline.com",), "category": "Money", "tier": "major",
     "skip_urls": ("/gold-rate-today/",), "skip_titles": "MONEY_FORECASTS"},
    {"name": "BusinessLine Rupee", "url": "https://www.thehindubusinessline.com/markets/forex/feeder/default.rss",
     "domains": ("thehindubusinessline.com",), "category": "Money", "tier": "major", "skip_titles": "MONEY_FORECASTS"},
    {"name": "Mint Money", "url": "https://www.livemint.com/rss/money",
     "domains": ("livemint.com",), "category": "Money", "tier": "major", "skip_titles": "MONEY_FORECASTS",
     "keywords": ("gold", "rupee", "nri", "non-resident", "remittance", "repo rate", "income tax", "fixed deposit", "epf", "insurance")},

    # ---- Economy & everyday money (prices, jobs, inflation, fuel; not stock tips)
    {"name": "BBC Business", "url": "https://feeds.bbci.co.uk/news/business/rss.xml",
     "domains": ("bbc.co.uk", "bbc.com"), "category": "Economy", "tier": "major"},
    {"name": "The Guardian Business", "url": "https://www.theguardian.com/business/rss",
     "domains": ("theguardian.com",), "category": "Economy", "tier": "major"},
    {"name": "The Hindu Business", "url": "https://www.thehindu.com/business/feeder/default.rss",
     "domains": ("thehindu.com",), "category": "Economy", "tier": "major"},
    {"name": "Reserve Bank of India", "url": "https://rbi.org.in/pressreleases_rss.xml",
     "domains": ("rbi.org.in",), "category": "Economy", "tier": "official",
     # Daily market notices (auctions, money market figures, bank penalties...) are for
     # bankers, not citizens. Policy news such as a repo rate change still comes through.
     "skip_titles": "RBI_ROUTINE"},

    # ---- Health
    {"name": "WHO", "url": "https://www.who.int/rss-feeds/news-english.xml",
     "domains": ("who.int",), "category": "Health", "tier": "official"},
    {"name": "BBC Health", "url": "https://feeds.bbci.co.uk/news/health/rss.xml",
     "domains": ("bbc.co.uk", "bbc.com"), "category": "Health", "tier": "major"},

    # ---- Science & Technology
    {"name": "BBC Technology", "url": "https://feeds.bbci.co.uk/news/technology/rss.xml",
     "domains": ("bbc.co.uk", "bbc.com"), "category": "Technology", "tier": "major"},
    {"name": "The Guardian Technology", "url": "https://www.theguardian.com/technology/rss",
     "domains": ("theguardian.com",), "category": "Technology", "tier": "major"},
    {"name": "BBC Science", "url": "https://feeds.bbci.co.uk/news/science_and_environment/rss.xml",
     "domains": ("bbc.co.uk", "bbc.com"), "category": "Science", "tier": "major"},
    {"name": "NASA", "url": "https://www.nasa.gov/feed/",
     "domains": ("nasa.gov",), "category": "Science", "tier": "official"},

    # ---- Explained: background articles that explain *why*, not just *what happened*
    {"name": "The Conversation", "url": "https://theconversation.com/global/articles.atom",
     "domains": ("theconversation.com",), "category": "Explained", "tier": "major"},

    # ---- Sports (results and major events only; remove this block if you do not want sports)
    {"name": "BBC Sport", "url": "https://feeds.bbci.co.uk/sport/rss.xml",
     "domains": ("bbc.co.uk", "bbc.com"), "category": "Sports", "tier": "major"},
    {"name": "The Hindu Sport", "url": "https://www.thehindu.com/sport/feeder/default.rss",
     "domains": ("thehindu.com",), "category": "Sports", "tier": "major"},
]

# Order shown to the reader, and how many stories to show per category.
CATEGORY_ORDER = ["Money", "Pravasi", "India", "Kerala", "Bahrain", "Gulf", "World", "Explained", "Economy", "Health",
                  "Technology", "Science", "Sports"]
PER_CATEGORY = {"Money": 4, "Pravasi": 5, "India": 6, "Kerala": 5, "Bahrain": 5, "Gulf": 5, "World": 6, "Economy": 4,
                "Explained": 4, "Health": 3, "Technology": 3, "Science": 3, "Sports": 3}

# Categories you do not want at all (e.g. {"Sports"}).
MUTED_CATEGORIES = set()

# How many different outlets must report a story before it is shown.
MIN_PUBLISHERS = 2
# Categories where one reputable outlet is enough (shown with a "1 source" label).
SINGLE_SOURCE_OK = {"Money", "Explained", "Kerala", "Pravasi", "Bahrain", "Gulf", "Health", "Technology", "Science", "Sports"}

# Only stories from the last N hours.
MAX_AGE_HOURS = 30
# Explainers stay useful longer than breaking news.
MAX_AGE_BY_CATEGORY = {"Explained": 96}
# Categories made of background articles, not events: shown as "Explainer", not as confirmed reports.
EXPLAINER_CATEGORIES = {"Explained"}

# ---- "Unwanted news" filter -------------------------------------------------
# Any headline/summary matching one of these (case-insensitive) is dropped.
BLOCK_WORDS = [
    "horoscope", "zodiac", "astrology", "celebrity", "celeb ", "gossip", "bollywood",
    "box office", "red carpet", "net worth", "dating", "girlfriend", "boyfriend",
    "wedding", "viral", "trolled", "reels", "influencer", "outfit", "fashion week",
    "you won't believe", "shocking", "jaw-dropping", "heartbreaking", "this is why",
    "quiz", "puzzle", "crossword", "recipe", "gift guide", "deals", "discount code",
    "sponsored", "advertorial", "web series", "ott release", "trailer", "teaser",
    "tv show", "reality show", "bigg boss", "k-pop",
    "podcast", "newsletter", "in pictures", "photo essay", "my secret life", "my life as",
]
# Links containing these path pieces are opinion/video/gallery pages, not news reports.
BLOCK_URL_PARTS = [
    "/opinion", "/comment", "/editorial", "/lifestyle", "/entertainment", "/video",
    "/videos", "/gallery", "/photos", "/podcast", "/sponsored", "/brandstudio",
    "/horoscope", "/astrology", "/cartoon", "/crossword", "/puzzle", "/quiz",
    "/partner-content", "-partner/", "/brand-studio", "/paid-content",
]
# Market-trading chatter you said you don't want in the daily news. (Economy news about
# prices, jobs, inflation or fuel stays; stock tips and trading calls go.)
BLOCK_TRADING = [
    "stocks to buy", "stock picks", "buy or sell", "target price", "price target",
    "technical analysis", "intraday", "top gainers", "top losers", "sensex today",
    "nifty today", "share price", "multibagger",
]

# ---- Routine official notices that are not news for a citizen ------------------
# Titles from a source with "skip_titles": "RBI_ROUTINE" are dropped when they match one of
# these (case-insensitive regular expressions). They are dropped from Today, Must know and the
# notification. Add or remove lines here if you want to see more or fewer RBI notices.
RBI_ROUTINE = [
    r"\bauction", r"money market operations", r"treasury bill", r"\bt-bill",
    r"variable rate (reverse )?repo", r"\bvrrr?\b", r"government securit", r"\bsdl\b",
    r"\bslbc\b", r"state level bankers", r"reserve money", r"weekly statistical supplement",
    r"sectoral deployment", r"lending and deposit rates", r"liquidity adjustment facility",
    r"standing deposit facility", r"marginal standing facility", r"open market operation",
    r"\bomo\b", r"underwriting", r"cut-off", r"buyback", r"switch of government",
    r"conversion of government", r"monetary penalty", r"certificate of registration",
    r"directions? under section 35a", r"amalgamation of", r"overseas investment", r"call money",
    r"forex swap", r"reference rate", r"redemption price",
]
SKIP_TITLE_LISTS = {"RBI_ROUTINE": RBI_ROUTINE}

# ---- "Must know" section: the last 7 days, only what every citizen should know -------------
# Categories that can appear in it (sports, technology, science and explainers stay in Today only).
MUST_KNOW_CATEGORIES = {"Money", "Pravasi", "India", "Kerala", "Bahrain", "Gulf", "World", "Economy", "Health"}
# A story qualifies if an official source reported it, OR 3+ outlets reported it, OR it stayed in the news 2+ days.
MUST_KNOW_MIN_OUTLETS = 3
MUST_KNOW_MIN_DAYS = 2
MUST_KNOW_LIMIT = 10          # total stories shown
MUST_KNOW_PER_CATEGORY = 4    # so one topic cannot fill the whole list
# Official sources that post many small notices a day. Their stories count for Must know only
# when at least one news outlet also reported them (a repo rate decision will be; a circular
# about branch rules will not). They still appear in Today.
MUST_KNOW_OFFICIAL_NEEDS_OUTLET = {"Reserve Bank of India"}

# ---- Top story on the Today tab ---------------------------------------------
# The big card prefers stories that are official or reported by 3+ outlets, and avoids these
# local-incident words (such stories still appear in the lists, just not as the top story).
LEAD_DEMOTE_WORDS = ["accident", "collides", "collision", "stabbed", "murder", "arrested", "robbery", "suicide"]
# Regular picture-of-the-day posts are not news, so they never become the top story.
LEAD_DEMOTE_TITLE_PATTERNS = [r"^apod:", r"picture of the day"]
LEAD_MIN_OUTLETS = 3

# ---- Money: gold and rupee news ----------------------------------------------
# Facts only: headlines that guess future prices or tell people what to buy are dropped.
MONEY_FORECASTS = [
    r"\bshould (you|i|investors)\b", r"\b(buy|sell|hold)\b", r"\boutlook\b", r"\bforecast", r"\bpredict",
    r"\bto (hit|touch|reach|cross)\b", r"\bwill (gold|rupee|silver)\b", r"\bmcx\b", r"\bstrateg", r"\bexperts? (say|suggest)",
    r"\bmultibagger", r"\bstocks?\b", r"\bmutual funds?\b", r"\bbitcoin|\bcrypto", r"\bbest\b", r"\btop \d+",
]
SKIP_TITLE_LISTS["MONEY_FORECASTS"] = MONEY_FORECASTS
# Gold and rupee stories from other business and Gulf feeds also go to Money.
MONEY_TITLE_PATTERN = r"\brupee\b|\bgold (price|rate|import|dut|loan|drops|falls|rises|slips|gains|climbs)"
MONEY_FROM_CATEGORIES = {"Economy", "Gulf", "India"}

# ---- Pravasi corner: news for Indians living in the Gulf --------------------
# Picked from the stories above (all outlets). A story goes here when it mentions a Gulf place
# AND a pravasi topic, or uses one of the PRAVASI_STRONG words. It is then shown here only,
# not again in its own category.
PRAVASI_PLACES = ["bahrain", "manama", "gulf", "gcc", "saudi", "riyadh", "jeddah", "uae", "dubai",
                  "abu dhabi", "sharjah", "qatar", "doha", "kuwait", "oman", "muscat", "west asia"]
PRAVASI_TOPICS = ["expat", "expatriate", "indian workers", "indian worker", "indians", "indian community",
                  "indian embassy", "indian nationals", "migrant", "work permit", "residency", "residence permit",
                  "work visa", "visit visa", "residence visa", "family visa", "golden visa", "visa fee",
                  "visa amnesty", "lmra", "labour", "labor", "gratuity", "remittance", "air india express", "airfare",
                  "air fare", "flights to kerala", "flight to kerala", "deport", "amnesty", "salary", "wage",
                  "end of service", "seafarers", "malayali", "keralite"]
PRAVASI_STRONG = ["pravasi", "norka", "non-resident indian", "nri ", "nris", "indian expats",
                  "indian expatriates", "gulf returnee", "gulf returnees", "emigration act", "loka kerala sabha"]
PRAVASI_SKIP_CATEGORIES = {"Explained", "Sports", "Technology", "Science", "Health"}

# ---- Learn tab ---------------------------------------------------------------
# Picture posts from NASA (titles that start "APOD:") go to the Learn tab, not the Science list.
PICTURE_TITLE_PATTERN = r"^apod:"
# Word of the day: Merriam-Webster's own feed (their definition and example sentence).
WORD_FEED = "https://www.merriam-webster.com/wotd/feed/rss2"
# Today's featured article and "On this day" from Wikipedia's free daily feed.
WIKI_FEED = "https://api.wikimedia.org/feed/v1/wikipedia/en/featured/{date}"
ON_THIS_DAY_COUNT = 3
# On this day: events with these words are skipped when there are calmer ones to show.
ON_THIS_DAY_AVOID = ["killed", "kill", "massacre", "bomb", "attack", "murder", "shot", "dies", "died",
                     "crash", "war", "execut", "terror", "riot"]
