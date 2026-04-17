"""
AITS — Improved Hybrid Recommender
Per-attraction RF scoring + target encoding support.
SRSD FR3.1-FR3.7
"""

import pickle, json, logging
import numpy as np
import pandas as pd
from pathlib import Path
from dataclasses import dataclass, field, asdict
from typing import List
from sklearn.metrics.pairwise import cosine_similarity

log = logging.getLogger(__name__)
MODEL_PATH    = Path("models/aits_model.pkl")
PROFILES_PATH = Path("models/attraction_profiles.json")
W_CBF, W_RF, W_KNN = 0.55, 0.25, 0.20


@dataclass
class TouristPreference:
    budget_min:    float     = 0.0
    budget_max:    float     = 200.0
    duration_days: int       = 1
    interests:     List[str] = field(default_factory=list)
    accommodation: str       = "No"
    travel_means:  str       = "walking"
    season:        str       = "dry"
    visitor_type:  str       = "international"
    nationality:   str       = "Other"
    raw_text:      str       = ""
    party_size:    int       = 1   # FR2.2, FR3.2


@dataclass
class RecommendationResult:
    rank:               int
    attraction_id:      str
    name:               str
    suitability_score:  float
    category:           str
    province:           str
    district:           str
    location_desc:      str
    description:        str
    activities:         List[str]
    interest_tags:      List[str]
    cost_low_usd:       float
    cost_high_usd:      float
    min_duration_hrs:   float
    max_duration_hrs:   float
    matched_reasons:    List[str]
    cbf_score:          float
    rf_score:           float
    knn_score:          float
    # Seasonal pricing fields
    season:             str    # 'dry' or 'rainy'
    seasonal_label:     str    # e.g. "Peak Season" / "Low Season"
    price_note:         str    # e.g. "15% discount in rainy season"
    discounted_low:     float  # adjusted cost_low after seasonal factor
    discounted_high:    float  # adjusted cost_high after seasonal factor
    seasonal_tip:       str    # activity tip for this season


class AITSRecommender:
    def __init__(self):
        self._a = self._p = None

    def load(self, model_path=MODEL_PATH, profiles_path=PROFILES_PATH):
        log.info("Loading model artifacts...")
        self._a = pickle.load(open(model_path, "rb"))
        self._p = json.load(open(profiles_path))
        self._precompute_attraction_features()
        log.info(f"Ready. Attractions: {len(self._p)}")
        return self

    def _precompute_attraction_features(self):
        """Cache static per-attraction features at load time for fast RF inference."""
        a = self._a
        att_m  = a.get("att_target_mean", {})
        cat_m  = a.get("cat_target_mean", {})
        prov_m = a.get("prov_target_mean", {})
        dist_m = a.get("dist_target_mean", {})
        enc    = a["encoders"]

        def e(col, val):
            try:    return int(enc[col].transform([str(val).lower().strip()])[0])
            except: return 0

        att_mean  = float(np.mean(list(att_m.values()))) if att_m else 84.0
        cat_mean  = float(np.mean(list(cat_m.values()))) if cat_m else 84.0
        prov_mean = float(np.mean(list(prov_m.values()))) if prov_m else 84.0
        dist_mean = float(np.mean(list(dist_m.values()))) if dist_m else 84.0

        self._att_static = {}
        for name in a["attraction_names"]:
            p = self._p.get(name, {})
            self._att_static[name] = {
                "cost_lo":    float(p.get("cost_low_usd", 100)),
                "cost_hi":    float(p.get("cost_high_usd", 200)),
                "min_dur":    float(p.get("min_duration_hrs", 8)),
                "max_dur":    float(p.get("max_duration_hrs", 16)),
                "infra_e":    e("infrastructure",   p.get("infrastructure", "medium")),
                "area_e":     e("area development", p.get("area development", "rural")),
                "att_enc":    float(att_m.get(name, att_mean)),
                "cat_enc":    float(cat_m.get(p.get("category",""), cat_mean)),
                "prov_enc":   float(prov_m.get(p.get("province",""), prov_mean)),
                "dist_enc":   float(dist_m.get(p.get("district",""), dist_mean)),
            }
        log.info(f"Precomputed static features for {len(self._att_static)} attractions")

    def recommend(self, pref: TouristPreference, top_n: int = 5) -> List[RecommendationResult]:
        top_n = max(3, min(10, top_n))
        a = self._a
        cbf = self._cbf(pref, a)
        rf  = self._rf(pref, a)
        knn = self._knn(pref, a)

        scores = {n: W_CBF*cbf.get(n,0) + W_RF*rf.get(n,0) + W_KNN*knn.get(n,0)
                    + self._seasonal_boost(pref, n)
                    + self._budget_fit_boost(pref, n)
                  for n in a["attraction_names"]}
        ranked_all = sorted(scores.items(), key=lambda x: x[1], reverse=True)

        # ── Relevance filter (FR3.2) ──────────────────────────────────────
        # Tier 1: matches interest AND within budget
        # Tier 2: matches interest but slightly over budget (up to 2x)
        # Tier 3: within budget (any category) — last resort to fill to 3
        def matches_interest(name):
            p = self._p.get(name, {}) if self._p else {}
            tags = str(p.get("interest_tags", "")).lower()
            acts = str(p.get("activities", "")).lower()
            cat  = str(p.get("category", "")).lower()
            return any(i.lower() in tags or i.lower() in acts or i.lower() in cat
                       for i in pref.interests)

        def within_budget(name, tolerance=1.0):
            if pref.budget_max <= 0:
                return True
            p = self._p.get(name, {}) if self._p else {}
            cost_lo = float(p.get("cost_low_usd", 0))
            # Free attractions (cost_lo == 0) always pass
            if cost_lo == 0:
                return True
            return cost_lo <= pref.budget_max * tolerance

        tier1 = [(n, s) for n, s in ranked_all if matches_interest(n) and within_budget(n)]
        tier2 = [(n, s) for n, s in ranked_all if matches_interest(n) and within_budget(n, 2.0)
                 and (n, s) not in tier1]
        # Tier 3: interest match regardless of budget — always prefer over unrelated
        tier3 = [(n, s) for n, s in ranked_all if matches_interest(n)
                 and (n, s) not in tier1 and (n, s) not in tier2]
        # Tier 4: no interest match — only used when interest pool is exhausted
        tier4 = [(n, s) for n, s in ranked_all
                 if (n, s) not in tier1 and (n, s) not in tier2 and (n, s) not in tier3]

        # Fill results: always exhaust interest-matching tiers before fallback
        # Never mix T4 with T1/T2/T3 unless there are literally no interest matches at all
        interest_pool = tier1 + tier2 + tier3
        if interest_pool:
            # Have interest matches — fill top_n from interest pool only
            combined = interest_pool[:top_n]
            # Only pad with T4 if we have fewer than 3 AND zero interest matches in budget
            if len(combined) < 3 and len(tier1) == 0 and len(tier2) == 0:
                combined += tier4[:3 - len(combined)]
        else:
            # No interest matches at all — fall back to budget-affordable options
            combined = tier4[:top_n]
        combined = combined[:top_n]

        results = []
        for rank, (name, score) in enumerate(combined, 1):
            p        = self._p.get(name, {})
            category = p.get("category", "")
            cost_lo  = float(p.get("cost_low_usd", 0))
            cost_hi  = float(p.get("cost_high_usd", 0))

            factor, s_label, price_note, s_tip = self._get_seasonal_pricing(pref, name, category)
            disc_lo = round(cost_lo * factor, 1) if cost_lo > 0 else 0.0
            disc_hi = round(cost_hi * factor, 1) if cost_hi > 0 else 0.0

            results.append(RecommendationResult(
                rank              = rank,
                attraction_id     = p.get("attraction_id",""),
                name              = name,
                suitability_score = round(min(100.0, score * 100), 1),
                category          = category,
                province          = p.get("province",""),
                district          = p.get("district",""),
                location_desc     = p.get("location_desc",""),
                description       = p.get("description",""),
                activities        = [x.strip() for x in p.get("activities","").split("|") if x.strip()],
                interest_tags     = [x.strip() for x in p.get("interest_tags","").split("|") if x.strip()],
                cost_low_usd      = cost_lo,
                cost_high_usd     = cost_hi,
                min_duration_hrs  = float(p.get("min_duration_hrs",0)),
                max_duration_hrs  = float(p.get("max_duration_hrs",0)),
                matched_reasons   = self._reasons(pref, name, p, cbf.get(name,0), rf.get(name,0)),
                cbf_score         = round(cbf.get(name,0)*100, 1),
                rf_score          = round(rf.get(name,0)*100, 1),
                knn_score         = round(knn.get(name,0)*100, 1),
                season            = pref.season,
                seasonal_label    = s_label,
                price_note        = price_note,
                discounted_low    = disc_lo,
                discounted_high   = disc_hi,
                seasonal_tip      = s_tip,
            ))
        return results

    # ── CBF ──────────────────────────────────────────────────────────────────
    def _cbf(self, pref, a):
        query = " ".join(pref.interests) + " " + pref.raw_text
        if not query.strip():
            return {n: 0.5 for n in a["attraction_names"]}
        vec  = a["tfidf"].transform([query])
        sims = cosine_similarity(vec, a["tfidf_matrix"]).flatten()
        scores = {n: float(sims[i]) for i, n in enumerate(a["attraction_names"])}

        query_lower = query.lower()
        for n in a["attraction_names"]:
            p = self._p.get(n, {}) if self._p else {}
            tags = p.get("interest_tags", "").lower()
            acts = p.get("activities", "").lower()

            # Boost if attraction name explicitly mentioned
            if n.lower() in query_lower:
                scores[n] = min(1.0, scores[n] + 0.5)

            # Boost if interest_tags match user interests (FR3.2)
            for interest in pref.interests:
                if interest.lower() in tags or interest.lower() in acts:
                    scores[n] = min(1.0, scores[n] + 0.12)

        return scores

    # ── RF (per-attraction scoring) ───────────────────────────────────────────
    def _rf(self, pref, a):
        enc      = a["encoders"]
        scaler   = a["scaler"]
        fc       = a.get("rf_feature_cols") or a.get("rf_features", [])
        num_raw  = a.get("num_raw") or a.get("num_src", [])
        num_norm = a.get("num_norm", [c + "_n" for c in num_raw])

        def e(col, val):
            try:    return int(enc[col].transform([str(val).lower().strip()])[0])
            except: return 0

        mid      = (pref.budget_min + pref.budget_max) / 2
        acc_flag = 1.0 if pref.accommodation == "Yes" else 0.0
        twoday   = 1.0 if pref.duration_days >= 2 else 0.0
        extra    = mid * 0.4
        total    = mid + extra
        rating   = 3.2

        # User-side encoded categoricals (same for all attractions)
        user_cats = {
            "accommodation_e": e("accommodation", pref.accommodation),
            "travel means_e":  e("travel means",  pref.travel_means),
            "time spent_e":    e("time spent", f"{pref.duration_days} day{'s' if pref.duration_days>1 else ''}"),
            "visitor_type_e":  e("visitor_type",  pref.visitor_type),
            "season_e":        e("season",         pref.season),
            "nationality_e":   e("nationality",    pref.nationality),
            "acc_flag":        acc_flag,
            "twoday":          twoday,
        }

        # Build all rows using precomputed static attraction features
        rows, names_order = [], []
        for att_name in a["attraction_names"]:
            s = self._att_static.get(att_name, {})
            cost_lo = s.get("cost_lo", mid * 0.6)
            cost_hi = s.get("cost_hi", mid * 1.4)
            min_dur = s.get("min_dur", pref.duration_days * 6)
            max_dur = s.get("max_dur", pref.duration_days * 12)

            row = dict(user_cats)
            row["infrastructure_e"]   = s.get("infra_e", 0)
            row["area development_e"] = s.get("area_e",  0)
            row["high_infra"]         = 0.5
            row["urban"]              = 0.5
            row["budget_in_range"]    = 1.0 if cost_lo <= mid <= cost_hi else 0.0

            num_vals = {
                "visiting only budget": mid,   "extra_cost":       extra,
                "total_budget":         total, "cost_low_usd":     cost_lo,
                "cost_high_usd":        cost_hi,"min_duration_hrs": min_dur,
                "max_duration_hrs":     max_dur,"rating":           rating,
                "budget_above_low":     max(0.0, mid - cost_lo),
                "budget_gap_high":      max(0.0, cost_hi - mid),
                "extra_pct_of_total":   extra / (total + 1),
                "cost_range":           cost_hi - cost_lo,
                "acc_x_extra":          acc_flag * extra,
                "acc_x_rating":         acc_flag * rating,
                "acc_x_twoday":         acc_flag * twoday,
                "extra_x_rating":       extra * rating,
                "infra_x_urban":        0.5 * 0.5,
                "infra_x_acc":          0.5 * acc_flag,
                "att_target_enc":       s.get("att_enc", 84.0),
                "cat_target_enc":       s.get("cat_enc", 84.0),
                "prov_target_enc":      s.get("prov_enc", 84.0),
                "dist_target_enc":      s.get("dist_enc", 84.0),
            }
            rows.append((row, [num_vals.get(c, 0) for c in num_raw]))
            names_order.append(att_name)

        # Batch scale and predict
        raw_matrix  = np.array([r[1] for r in rows], dtype=float)
        norm_matrix = scaler.transform(raw_matrix) if raw_matrix.shape[1] > 0 else raw_matrix

        feature_rows = []
        for i, (row, _) in enumerate(rows):
            for j, col in enumerate(num_norm):
                row[col] = float(norm_matrix[i, j])
            row["visiting_budget_norm"] = row.get("visiting only budget_n", 0)
            row["total_budget_norm"]    = row.get("total_budget_n", 0)
            row["rating_norm"]          = row.get("rating_n", 0)
            feature_rows.append({c: row.get(c, 0) for c in fc})

        X     = pd.DataFrame(feature_rows, columns=fc)
        preds = a["rf"].predict(X)
        return {name: float(preds[i]) / 100.0 for i, name in enumerate(names_order)}

    # ── KNN ───────────────────────────────────────────────────────────────────
    def _knn(self, pref, a):
        enc = a["encoders"]
        kf  = a["knn_features"]

        def e(col, val):
            try:    return int(enc[col].transform([str(val).lower().strip()])[0])
            except: return 0

        mid = (pref.budget_min + pref.budget_max) / 2
        row = {
            "accommodation_e":      e("accommodation", pref.accommodation),
            "travel means_e":       e("travel means", pref.travel_means),
            "time spent_e":         e("time spent", f"{pref.duration_days} day{'s' if pref.duration_days>1 else ''}"),
            "season_e":             e("season", pref.season),
            "visitor_type_e":       e("visitor_type", pref.visitor_type),
            "acc_flag":             1.0 if pref.accommodation=="Yes" else 0.0,
            "twoday":               1.0 if pref.duration_days>=2 else 0.0,
            "visiting_budget_norm": min(1.0, mid/200.0),
            "total_budget_norm":    min(1.0, (mid*1.4)/300.0),
            "rating_norm":          0.6,
        }
        X = np.array([[row.get(c, 0) for c in kf]], dtype=float)
        dists, _ = a["knn"].kneighbors(X, n_neighbors=5)
        sim = float(1.0 / (1.0 + dists[0].mean()))
        return {n: sim for n in a["attraction_names"]}

    # ── Reasons (FR3.10 — explicit preference factor explanations) ───────────
    def _reasons(self, pref, name, p, cbf_s, rf_s):
        reasons = []
        tags = p.get("interest_tags","").lower()
        acts = p.get("activities","").lower()
        for interest in pref.interests:
            if interest.lower() in tags or interest.lower() in acts:
                reasons.append(f"Matches your interest in {interest}")
        cl = p.get("cost_low_usd", 999)
        ch = p.get("cost_high_usd", 9999)
        if cl <= pref.budget_max:
            reasons.append(f"Within your budget (from ${cl:.0f}–${ch:.0f} USD)")
        if pref.accommodation == "Yes" and "accommodation" in acts + tags:
            reasons.append("Overnight accommodation available")
        if pref.duration_days >= 2 and float(p.get("max_duration_hrs", 0)) >= 16:
            reasons.append(f"Suitable for your {pref.duration_days}-day trip")
        if pref.party_size > 1:
            reasons.append(f"Good for groups ({pref.party_size} people)")
        if cbf_s > 0.15:
            reasons.append(f"Strong activity match ({cbf_s*100:.0f}% content similarity)")
        if rf_s > 0.75:
            reasons.append("High predicted suitability for your profile")
        return reasons[:4] if reasons else ["Good overall match for your travel preferences"]

    # ── Seasonal pricing & weighting (FR3.11) ────────────────────────────────
    # Discount/premium rates per category and specific attractions
    # Rainy season = low demand = discounts; Dry season = peak = premiums
    SEASONAL_PRICING = {
        # (dry_factor, rainy_factor)  — multiplier on base price
        # >1.0 = premium, <1.0 = discount
        "Wildlife":    (1.20, 0.75),   # gorilla/safari: peak premium, rainy discount
        "Nature":      (1.10, 0.80),   # forest parks: moderate swing
        "Adventure":   (1.15, 0.85),   # hiking/caves: dry premium
        "Relaxation":  (1.10, 0.90),   # lakes: slight swing
        "Cultural":    (1.00, 0.90),   # museums/arts: rainy slight discount
        "Historical":  (1.00, 0.95),   # memorials: nearly flat
    }
    # Per-attraction overrides (more precise)
    ATTRACTION_PRICING = {
        "Volcanoes National Park":        (1.30, 0.70),  # gorilla: huge swing
        "Akagera National Park":          (1.25, 0.75),  # safari: big swing
        "Nyungwe National Park":          (1.05, 0.85),  # good both seasons
        "Gishwati-Mukura National Park":  (1.00, 0.80),  # rainy = chimp season
        "Lake Kivu - Rubavu":             (1.15, 0.85),
        "Lake Kivu - Karongi":            (1.15, 0.85),
        "Lake Muhazi":                    (1.10, 0.90),
        "Buhanga Eco Park":               (1.00, 0.85),
        "Bugesera Ecotourism Site":       (1.05, 0.90),
        "Canopy Walk Nyungwe":            (1.10, 0.80),
        "Musanze Caves":                  (1.10, 0.85),
        "Rwanda Art Museum":              (1.00, 0.95),
        "Inema Arts Center":              (1.00, 0.95),
        "Kigali Genocide Memorial":       (1.00, 1.00),  # free — no change
        "Nyanza Royal Palace Museum":     (1.00, 0.95),
    }
    SEASONAL_TIPS = {
        "dry": {
            "Wildlife":   "Best time for gorilla trekking & safari — clear trails, excellent visibility.",
            "Nature":     "Ideal for hiking and canopy walks — dry paths, stunning views.",
            "Adventure":  "Peak season for outdoor activities — caves and trails fully accessible.",
            "Relaxation": "Perfect beach & water sports weather on Rwanda's lakes.",
            "Cultural":   "Comfortable sightseeing weather for museums and art galleries.",
            "Historical": "Good weather for outdoor memorial visits.",
        },
        "rainy": {
            "Wildlife":   "Lush green landscapes — great for birdwatching & chimp trekking. Fewer crowds.",
            "Nature":     "Forest at its most vibrant — waterfalls at peak flow, rich biodiversity.",
            "Adventure":  "Some trails may be muddy — check conditions before visiting.",
            "Relaxation": "Quieter lakeside experience — lower prices, fewer tourists.",
            "Cultural":   "Great time for indoor cultural experiences — galleries and museums.",
            "Historical": "Quieter visits with lower prices — respectful atmosphere.",
        }
    }

    def _get_seasonal_pricing(self, pref, name, category):
        """Returns (factor, label, price_note, tip) for this attraction + season."""
        # Per-attraction override takes priority over category default
        if name in self.ATTRACTION_PRICING:
            dry_f, rainy_f = self.ATTRACTION_PRICING[name]
        else:
            dry_f, rainy_f = self.SEASONAL_PRICING.get(category, (1.0, 1.0))

        factor = dry_f if pref.season == "dry" else rainy_f
        cat    = category if category in self.SEASONAL_TIPS["dry"] else "Cultural"

        if pref.season == "dry":
            label = "Peak Season 🌞"
            if dry_f > 1.05:
                pct  = round((dry_f - 1.0) * 100)
                note = f"+{pct}% peak season pricing"
            else:
                note = "Standard pricing"
        else:
            label = "Low Season 🌧️"
            if rainy_f < 0.98:
                pct  = round((1.0 - rainy_f) * 100)
                note = f"{pct}% rainy season discount"
            else:
                note = "Standard pricing"

        tip = self.SEASONAL_TIPS[pref.season].get(cat, "")
        return factor, label, note, tip

    def _seasonal_boost(self, pref, name):
        """Score boost based on season suitability (used in ranking)."""
        p        = self._p.get(name, {}) if self._p else {}
        category = p.get("category", "")
        if name in self.ATTRACTION_PRICING:
            dry_f, rainy_f = self.ATTRACTION_PRICING[name]
        else:
            dry_f, rainy_f = self.SEASONAL_PRICING.get(category, (1.0, 1.0))
        # Convert pricing factor to a ranking boost
        # High dry factor in dry season = boost; high rainy factor in rainy = boost
        factor = dry_f if pref.season == "dry" else rainy_f
        return round((factor - 1.0) * 0.25, 3)  # scale to score range

    # ── Budget fit (FR3.2) ────────────────────────────────────────────────────
    def _budget_fit_boost(self, pref, name):
        """Boost affordable attractions, penalize over-budget ones."""
        if not self._p or pref.budget_max <= 0:
            return 0.0
        p = self._p.get(name, {})
        cost_lo = float(p.get("cost_low_usd", 0))
        cost_hi = float(p.get("cost_high_usd", 9999))
        if cost_lo == 0:
            return 0.01  # free attractions get a tiny boost, not a big one
        if cost_lo <= pref.budget_max:
            return 0.05 if cost_hi <= pref.budget_max else 0.02
        else:
            # Hard penalty: scales with how far over budget
            overage = (cost_lo - pref.budget_max) / max(pref.budget_max, 1)
            return -min(0.60, overage * 0.40)
