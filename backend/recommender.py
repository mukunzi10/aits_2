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
        # Primary: attractions matching at least one interest AND within budget
        # Fallback: best scoring affordable attractions if primary < 3
        def matches_interest(name):
            p = self._p.get(name, {}) if self._p else {}
            tags = p.get("interest_tags", "").lower()
            acts = p.get("activities", "").lower()
            return any(i.lower() in tags or i.lower() in acts for i in pref.interests)

        def within_budget(name):
            if pref.budget_max <= 0:
                return True
            p = self._p.get(name, {}) if self._p else {}
            return float(p.get("cost_low_usd", 0)) <= pref.budget_max * 1.15  # 15% tolerance

        primary   = [(n, s) for n, s in ranked_all if matches_interest(n) and within_budget(n)]
        secondary = [(n, s) for n, s in ranked_all if (n, s) not in primary and within_budget(n)]

        # Fill to top_n: primary first, then secondary if needed
        combined = primary[:top_n]
        if len(combined) < 3:
            needed = 3 - len(combined)
            combined += secondary[:needed]
        combined = combined[:top_n]

        results = []
        for rank, (name, score) in enumerate(combined, 1):
            p = self._p.get(name, {})
            results.append(RecommendationResult(
                rank              = rank,
                attraction_id     = p.get("attraction_id",""),
                name              = name,
                suitability_score = round(min(100.0, score * 100), 1),
                category          = p.get("category",""),
                province          = p.get("province",""),
                district          = p.get("district",""),
                location_desc     = p.get("location_desc",""),
                description       = p.get("description",""),
                activities        = [x.strip() for x in p.get("activities","").split("|") if x.strip()],
                interest_tags     = [x.strip() for x in p.get("interest_tags","").split("|") if x.strip()],
                cost_low_usd      = float(p.get("cost_low_usd",0)),
                cost_high_usd     = float(p.get("cost_high_usd",0)),
                min_duration_hrs  = float(p.get("min_duration_hrs",0)),
                max_duration_hrs  = float(p.get("max_duration_hrs",0)),
                matched_reasons   = self._reasons(pref, name, p, cbf.get(name,0), rf.get(name,0)),
                cbf_score         = round(cbf.get(name,0)*100, 1),
                rf_score          = round(rf.get(name,0)*100, 1),
                knn_score         = round(knn.get(name,0)*100, 1),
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

    # ── Seasonal weighting (FR3.11) ───────────────────────────────────────────
    def _seasonal_boost(self, pref, name):
        """Boost attractions based on season suitability."""
        SEASONAL = {
            "dry": {
                "Volcanoes National Park": 0.10,
                "Akagera National Park":   0.10,
                "Nyungwe National Park":   0.05,
                "Lake Kivu - Rubavu":      0.08,
                "Lake Kivu - Karongi":     0.08,
            },
            "rainy": {
                "Nyungwe National Park":          0.10,
                "Gishwati-Mukura National Park":  0.08,
                "Buhanga Eco Park":               0.06,
                "Kigali Genocide Memorial":       0.05,
                "Inema Arts Center":              0.05,
            }
        }
        return SEASONAL.get(pref.season, {}).get(name, 0.0)

    # ── Budget fit (FR3.2) ────────────────────────────────────────────────────
    def _budget_fit_boost(self, pref, name):
        """Boost affordable attractions, penalize over-budget ones."""
        if not self._p or pref.budget_max <= 0:
            return 0.0
        p = self._p.get(name, {})
        cost_lo = float(p.get("cost_low_usd", 0))
        cost_hi = float(p.get("cost_high_usd", 9999))
        if cost_lo <= pref.budget_max:
            return 0.05 if cost_hi <= pref.budget_max else 0.02
        else:
            overage = (cost_lo - pref.budget_max) / max(pref.budget_max, 1)
            return -min(0.30, overage * 0.20)
