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

# Maps user keywords → attraction name fragments (must match keys in attraction_profiles.json)
ATTRACTION_KW = {
    "volcanoes national park":  "Volcanoes National Park",
    "volcanoes":                "Volcanoes National Park",
    "volcano":                  "Volcanoes National Park",
    "gorilla":                  "Volcanoes National Park",
    "gorillas":                 "Volcanoes National Park",
    "gorilla trekking":         "Volcanoes National Park",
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
    "art":                      "Inema Arts Center",
    "bugesera":                 "Bugesera Ecotourism Site",
    "lake muhazi":              "Lake Muhazi",
    "muhazi":                   "Lake Muhazi",
    "lake bulera":              "Lake Bulera",
    "bulera":                   "Lake Bulera",
    "musanze caves":            "Musanze Caves",
    "musanze":                  "Musanze Caves",
    "buhanga":                  "Buhanga Eco Park",
    "rusumo":                   "Rusumo Falls",
    "falls":                    "Rusumo Falls",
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
    r"\$\s*(\d+(?:\.\d+)?)\s*(?:to|-|–|and)\s*\$?\s*(\d+(?:\.\d+)?)",
    r"(\d+(?:\.\d+)?)\s*(?:to|-|–|and)\s*(\d+(?:\.\d+)?)\s*(?:usd|dollars?|\$)",
    r"(?:under|below|max|less than|up to|within)\s*\$?\s*(\d+(?:\.\d+)?)",
    r"(?:budget|spend|cost|afford|willing to pay)[^\d]*(\d+(?:\.\d+)?)",
    r"(\d{2,})\s*(?:usd|dollars?|\$)",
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
    bmin, bmax = _budget(t)
    # Append matched attraction names to raw_text so TF-IDF picks them up
    boosted_text = text + " " + " ".join(_matched_attractions(t))
    return TouristPreference(
        budget_min    = bmin,
        budget_max    = bmax,
        duration_days = _duration(t),
        interests     = _interests(t),
        accommodation = _accommodation(t),
        travel_means  = _travel(t),
        season        = _season(t),
        visitor_type  = _visitor_type(t),
        nationality   = _nationality(t),
        raw_text      = boosted_text,
    )


def _matched_attractions(t: str) -> List[str]:
    """Return attraction names that match keywords in the query (longest match first)."""
    matched = []
    seen = set()
    # Sort by keyword length descending so "gorilla trekking" beats "gorilla"
    for kw, name in sorted(ATTRACTION_KW.items(), key=lambda x: len(x[0]), reverse=True):
        if kw in t and name not in seen:
            matched.append(name)
            seen.add(name)
    return matched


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
    r"\$\s*(\d+(?:\.\d+)?)\s*(?:to|-|–|and)\s*\$?\s*(\d+(?:\.\d+)?)",
    r"(\d+(?:\.\d+)?)\s*(?:to|-|–|and)\s*(\d+(?:\.\d+)?)\s*(?:usd|dollars?|\$)",
    r"(?:under|below|max|less than|up to|within)\s*\$?\s*(\d+(?:\.\d+)?)",
    r"(?:budget|spend|cost|afford|willing to pay)[^\d]*(\d+(?:\.\d+)?)",
    r"(\d{2,})\s*(?:usd|dollars?|\$)",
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
    bmin, bmax = _budget(t)
    return TouristPreference(
        budget_min    = bmin,
        budget_max    = bmax,
        duration_days = _duration(t),
        interests     = _interests(t),
        accommodation = _accommodation(t),
        travel_means  = _travel(t),
        season        = _season(t),
        visitor_type  = _visitor_type(t),
        nationality   = _nationality(t),
        raw_text      = text,
    )


def _budget(t):
    for pat in BUDGET_PAT:
        m = re.search(pat, t)
        if m:
            nums = [float(g) for g in m.groups() if g]
            if len(nums) >= 2:
                return min(nums), max(nums)
            v = nums[0]
            if any(w in t for w in ["under","below","max","less","up to","within"]):
                return 0.0, v
            return max(0.0, v - 40), v + 60
    return 0.0, 150.0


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
    if any(w in t for w in ["rwandan","local","domestic","from rwanda","kigali resident"]):
        return "domestic"
    if any(w in t for w in ["kenya","kenya","uganda","tanzania","east africa","east african"]):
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
