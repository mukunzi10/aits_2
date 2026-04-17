"""
AITS — NLP Preference Extractor
Maps chatbot natural language → TouristPreference
SRSD FR2.2, FR2.3, FR3.7
"""

import re, logging
from typing import List
from recommender import TouristPreference

log = logging.getLogger(__name__)

INTEREST_KW = {
    "wildlife":    ["wildlife","gorilla","chimp","chimpanzee","safari","monkey","bird","big five","game drive","rhino","lion","elephant","hippo"],
    "eco-tourism": ["eco","forest","nature","environment","conservation","canopy","rainforest","green","ecosystem","botanical"],
    "adventure":   ["adventure","hike","hiking","trek","trekking","climb","cave","explore","canopy walk","zipline","extreme"],
    "historical":  ["history","historical","memorial","genocide","museum","heritage","royal","palace","cultural heritage","ancient","colonial"],
    "cultural":    ["culture","cultural","art","local","traditional","community","craft","village","arts center","gallery","rwandan culture"],
    "relaxation":  ["relax","relaxation","lake","beach","leisure","peaceful","quiet","resort","spa","unwind","scenic","boat ride","swim","kayak","island"],
    "MICE":        ["conference","meeting","incentive","event","business trip","corporate","convention","seminar","workshop"],
    "nature":      ["nature","national park","park","trees","flowers","birds","wildlife reserve","wetland","volcanic","mountain"],
}

ATTRACTION_KW = {
    "volcanoes national park":  "Volcanoes National Park",
    "volcanoes":                "Volcanoes National Park",
    "volcano":                  "Volcanoes National Park",
    "gorilla trekking":         "Volcanoes National Park",
    "gorillas":                 "Volcanoes National Park",
    "gorilla":                  "Volcanoes National Park",
    "akagera":                  "Akagera National Park",
    "nyungwe":                  "Nyungwe National Park",
    "canopy walk":              "Canopy Walk Nyungwe",
    "gishwati":                 "Gishwati-Mukura National Park",
    "lake kivu":                "Lake Kivu",
    "kivu":                     "Lake Kivu",
    "kigali genocide":          "Kigali Genocide Memorial",
    "genocide memorial":        "Kigali Genocide Memorial",
    "kigali memorial":          "Kigali Genocide Memorial",
    "king's palace":            "King's Palace Museum",
    "kings palace":             "King's Palace Museum",
    "nyanza":                   "King's Palace Museum",
    "inema":                    "Inema Arts Center",
    "bugesera":                 "Bugesera Ecotourism Site",
    "lake muhazi":              "Lake Muhazi",
    "muhazi":                   "Lake Muhazi",
    "lake bulera":              "Lake Bulera",
    "bulera":                   "Lake Bulera",
    "musanze caves":            "Musanze Caves",
    "musanze":                  "Musanze Caves",
    "cave":                     "Musanze Caves",
    "caves":                    "Musanze Caves",
    "buhanga":                  "Buhanga Eco Park",
    "rusumo":                   "Rusumo Falls",
}

TRAVEL_KW = {
    "car":     ["car","drive","driving","vehicle","road","taxi","moto"],
    "boat":    ["boat","water","kayak","cruise","ferry","canoe","lake transport"],
    "walking": ["walk","walking","hike","trek","foot","backpack","on foot"],
}

SEASON_KW = {
    "dry":   ["dry","sunny","warm","hot","june","july","august","september","january","february","less rain","clear skies"],
    "rainy": ["rainy","rain","wet","green","lush","april","may","october","november","monsoon"],
}

ACC_KW  = ["hotel","lodge","camp","resort","stay","overnight","night","accommodation","sleep","room","hostel","airbnb"]
BUDGET_PAT = [
    r"\$\s*(\d+(?:\.\d+)?)\s*(?:to|-|–|and)\s*\$?\s*(\d+(?:\.\d+)?)",   # $100-$200
    r"(\d+(?:\.\d+)?)\s*(?:to|-|–|and)\s*(\d+(?:\.\d+)?)\s*(?:usd|dollars?|\$)",  # 100-200 usd
    r"(?:under|below|max|less than|up to|within)\s*\$?\s*(\d+(?:\.\d+)?)",  # under $50
    r"\$\s*(\d+(?:\.\d+)?)",                                               # $40
    r"(\d{2,})\s*(?:usd|dollars?)",                                        # 40 usd
    r"(?:budget|spend|cost|afford|willing to pay)\s+(?:of\s+)?\$?\s*(\d{2,}(?:\.\d+)?)",  # budget $40 (min 2 digits)
]
RWF_TO_USD = 1 / 1300.0  # approximate conversion rate

PARTY_PAT = [
    r"(\d+)\s*(?:people|persons?|travelers?|tourists?|of us|pax|guests?)",
    r"(?:group of|party of|we are|there are)\s*(\d+)",
    r"(?:solo|alone|by myself)",
    r"(?:couple|two of us|2 of us)",
    r"(?:family)",
]
DUR_PAT   = [r"(\d+)\s*(?:day|days)", r"(\d+)\s*(?:night|nights)", r"(\d+)\s*(?:hr|hrs|hour|hours)"]
DUR_WORDS = {"one":1,"two":2,"three":3,"four":4,"five":5,"six":6,"seven":7,"a day":1,"a week":7,"half day":1}
NAT_MAP   = {
    "french":"France","french tourist":"France",
    "american":"USA","us tourist":"USA","from america":"USA",
    "german":"Germany","british":"UK","uk":"UK",
    "kenyan":"Kenya","ugandan":"Uganda","tanzanian":"Tanzania","rwandan":"Rwanda",
    "chinese":"China","indian":"India","dutch":"Netherlands","belgian":"Belgium",
}


def extract_preferences(text: str) -> TouristPreference:
    t = text.lower().strip()
    visitor_type = _visitor_type(t)
    bmin, bmax = _budget(t, visitor_type)
    boosted_text = text + " " + " ".join(_matched_attractions(t))
    return TouristPreference(
        budget_min    = bmin,
        budget_max    = bmax,
        duration_days = _duration(t),
        interests     = _interests(t),
        accommodation = _accommodation(t),
        travel_means  = _travel(t),
        season        = _season(t),
        visitor_type  = visitor_type,
        nationality   = _nationality(t),
        raw_text      = boosted_text,
        party_size    = _party_size(t),
    )


def _budget(t, visitor_type='international'):
    # Default budgets per visitor type (from dataset analysis)
    DEFAULTS = {
        'international': (0.0, 38.0),
        'regional':      (0.0, 26.0),
        'domestic':      (0.0, 17.0),
    }
    # RWF patterns first (FR2.2)
    rwf_range = re.search(r"([\d,]+)\s*(?:to|-|–|and)\s*([\d,]+)\s*(?:rwf|frw|francs?)", t)
    if rwf_range:
        lo = float(rwf_range.group(1).replace(',','')) * RWF_TO_USD
        hi = float(rwf_range.group(2).replace(',','')) * RWF_TO_USD
        return round(min(lo,hi),1), round(max(lo,hi),1)
    rwf_max = re.search(r"(?:under|below|max|up to|within)\s*([\d,]+)\s*(?:rwf|frw|francs?)", t)
    if rwf_max:
        v = float(rwf_max.group(1).replace(',','')) * RWF_TO_USD
        return 0.0, round(v, 1)
    rwf_single = re.search(r"(\d[\d,]{3,})\s*(?:rwf|frw|francs?)", t)
    if rwf_single:
        v = float(rwf_single.group(1).replace(',','')) * RWF_TO_USD
        return 0.0, round(v, 1)
    # USD patterns
    for pat in BUDGET_PAT[:5]:
        m = re.search(pat, t)
        if m:
            nums = [float(g) for g in m.groups() if g]
            if len(nums) >= 2:
                return min(nums), max(nums)
            v = nums[0]
            if any(w in t for w in ["under","below","max","less","up to","within"]):
                return 0.0, v
            # Single amount — treat as max budget, not a range
            return 0.0, v
    return DEFAULTS.get(visitor_type, (0.0, 38.0))


def _party_size(t):
    """FR2.2 — extract travel party size."""
    if any(w in t for w in ["solo","alone","by myself","just me"]):
        return 1
    if any(w in t for w in ["couple","two of us","2 of us","honeymoon"]):
        return 2
    if "family" in t:
        return 4
    for pat in PARTY_PAT[:2]:
        m = re.search(pat, t)
        if m:
            return max(1, int(m.group(1)))
    return 1


def _matched_attractions(t: str) -> List[str]:
    """Return attraction names matching keywords in query (longest match first)."""
    matched, seen = [], set()
    for kw, name in sorted(ATTRACTION_KW.items(), key=lambda x: len(x[0]), reverse=True):
        if kw in t and name not in seen:
            matched.append(name)
            seen.add(name)
    return matched


def _duration(t):
    for k, v in DUR_WORDS.items():
        if k in t:
            return v
    for pat in DUR_PAT:
        m = re.search(pat, t)
        if m:
            v = int(m.group(1))
            if "hr" in pat or "hour" in pat:
                return max(1, v // 8)
            return max(1, v)
    return 1


def _interests(t):
    found = [tag for tag, kws in INTEREST_KW.items() if any(k in t for k in kws)]
    # Infer from category words
    if not found:
        if any(w in t for w in ["park","forest","mountain","volcano"]):  found.append("nature")
        if any(w in t for w in ["history","war","past","memorial"]):      found.append("historical")
        if any(w in t for w in ["fun","enjoy","explore"]):                found.append("adventure")
    return found if found else ["wildlife","cultural"]


def _travel(t):
    for means, kws in TRAVEL_KW.items():
        if any(k in t for k in kws):
            return means
    return "walking"


def _season(t):
    for season, kws in SEASON_KW.items():
        if any(k in t for k in kws):
            return season
    return "dry"


def _accommodation(t):
    return "Yes" if any(w in t for w in ACC_KW) else "No"


def _visitor_type(t):
    if any(w in t for w in ["rwandan","local","domestic","from rwanda","kigali resident","rwanda resident","i am rwandan","i live in rwanda"]):
        return "domestic"
    if any(w in t for w in ["kenya","uganda","tanzania","burundi","congo","east africa","east african","regional","from east africa"]):
        return "regional"
    return "international"


def _nationality(t):
    for keyword, nat in NAT_MAP.items():
        if keyword in t:
            return nat
    if "rwandan" in t or "from rwanda" in t:  return "Rwanda"
    if "kenyan"  in t or "from kenya"  in t:  return "Kenya"
    if "ugandan" in t or "from uganda" in t:  return "Uganda"
    return "Other"
