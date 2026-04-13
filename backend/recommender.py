"""
AITS — Hybrid Recommendation Engine  (high-accuracy variant)
Weights: 55% TF-IDF CBF + 25% RF Regressor + 20% KNN CF
SRSD FR3.1–FR3.7
"""

import pickle, json, logging
import numpy as np
import pandas as pd
from pathlib import Path
from dataclasses import dataclass, field, asdict
from typing import List, Optional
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
        log.info(f"Ready. Attractions: {len(self._p)}")
        return self

    # ── public ──────────────────────────────────────────────────────────────
    def recommend(self, pref: TouristPreference, top_n: int = 5) -> List[RecommendationResult]:
        top_n = max(3, min(10, top_n))
        a = self._a

        cbf = self._cbf(pref, a)
        rf  = self._rf(pref, a)
        knn = self._knn(pref, a)

        scores = {
            n: W_CBF*cbf.get(n,0) + W_RF*rf.get(n,0) + W_KNN*knn.get(n,0)
            for n in a["attraction_names"]
        }
        ranked = sorted(scores.items(), key=lambda x: x[1], reverse=True)[:top_n]

        results = []
        for rank, (name, score) in enumerate(ranked, 1):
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
                matched_reasons   = self._reasons(pref, name, p, score, cbf.get(name,0), rf.get(name,0)),
                cbf_score         = round(cbf.get(name,0)*100, 1),
                rf_score          = round(rf.get(name,0)*100, 1),
                knn_score         = round(knn.get(name,0)*100, 1),
            ))
        return results

    # ── CBF ─────────────────────────────────────────────────────────────────
    def _cbf(self, pref, a):
        query = " ".join(pref.interests) + " " + pref.raw_text
        if not query.strip():
            return {n: 0.5 for n in a["attraction_names"]}
        qvec = a["tfidf"].transform([query])
        sims = cosine_similarity(qvec, a["tfidf_matrix"]).flatten()
        scores = {n: float(sims[i]) for i, n in enumerate(a["attraction_names"])}

        # Boost any attraction whose name appears directly in the query
        query_lower = query.lower()
        for n in a["attraction_names"]:
            if n.lower() in query_lower:
                scores[n] = min(1.0, scores[n] + 0.5)

        return scores

    # ── RF ──────────────────────────────────────────────────────────────────
    def _rf(self, pref, a):
        enc, sc = a["encoders"], a["scaler"]

        def e(col, val, default=0):
            try:    return int(enc[col].transform([str(val).lower().strip()])[0])
            except: return default

        mid = (pref.budget_min + pref.budget_max) / 2
        raw = np.array([[mid, mid*0.4, mid*1.2, mid*0.7, mid*1.5,
                         float(pref.duration_days*8), float(pref.duration_days*12), 3.2]])
        n = sc.transform(pd.DataFrame(raw, columns=a["num_src"]))[0]

        duration_label = f"{pref.duration_days} day{'s' if pref.duration_days>1 else ''}"
        budget_fit = 0.8  # mid estimate without profile

        row = {
            "accommodation_enc":            e("accommodation",          pref.accommodation),
            "infrastructure_enc":           1,
            "medical health support_enc":   0,
            "security_enc":                 0,
            "area development_enc":         0,
            "season_enc":                   e("season",                 pref.season),
            "tour guide_enc":               0,
            "travel means_enc":             e("travel means",           pref.travel_means),
            "time spent_enc":               e("time spent",             duration_label),
            "visitor_type_enc":             e("visitor_type",           pref.visitor_type),
            "nationality_enc":              e("nationality",            pref.nationality),
            "category_enc":                 0,
            "province_enc":                 0,
            "district_enc":                 0,
            "visiting_budget_norm":         n[0],
            "extra_cost_norm":              n[1],
            "total_budget_norm":            n[2],
            "cost_low_norm":                n[3],
            "cost_high_norm":               n[4],
            "min_duration_norm":            n[5],
            "max_duration_norm":            n[6],
            "rating_norm":                  n[7],
            "budget_fit":                   budget_fit,
            "duration_fit":                 1.0 if pref.duration_days >= 2 else 0.8,
            "quality_score":                0.7,
            "budget_per_day_norm":          n[0],
            "rating_norm2":                 n[7],
        }
        X    = pd.DataFrame([row])[a["rf_features"]]
        pred = float(a["rf"].predict(X)[0])
        return {n_: pred/100.0 for n_ in a["attraction_names"]}

    # ── KNN ─────────────────────────────────────────────────────────────────
    def _knn(self, pref, a):
        enc, sc = a["encoders"], a["scaler"]

        def e(col, val, default=0):
            try:    return int(enc[col].transform([str(val).lower().strip()])[0])
            except: return default

        mid = (pref.budget_min + pref.budget_max) / 2
        raw = np.array([[mid, mid*1.2, 0, 0, 0, 0, 0, 3.2]])
        n   = sc.transform(pd.DataFrame(raw, columns=a["num_src"]))[0]

        row = pd.DataFrame([[
            n[0], n[2],
            e("accommodation", pref.accommodation),
            e("travel means",  pref.travel_means),
            e("time spent",    f"{pref.duration_days} day{'s' if pref.duration_days>1 else ''}"),
            e("season",        pref.season),
            e("visitor_type",  pref.visitor_type),
            n[7], 0.8,
        ]], columns=a["knn_features"])
        dists, _ = a["knn"].kneighbors(row, n_neighbors=10)
        sim      = float(1.0 / (1.0 + dists[0].mean()))
        return {n_: sim for n_ in a["attraction_names"]}

    # ── Explanation ──────────────────────────────────────────────────────────
    def _reasons(self, pref, name, p, score, cbf_s, rf_s):
        reasons = []
        tags = p.get("interest_tags","").lower()
        acts = p.get("activities","").lower()
        for interest in pref.interests:
            if interest.lower() in tags or interest.lower() in acts:
                reasons.append(f"Matches your interest in {interest}")
        cl = p.get("cost_low_usd", 999)
        if cl <= pref.budget_max:
            reasons.append(f"Within your budget (from ${cl:.0f} USD)")
        if pref.accommodation == "Yes":
            reasons.append("Overnight accommodation available")
        if cbf_s > 0.2:
            reasons.append(f"Strong activity match ({cbf_s*100:.0f}% content similarity)")
        if rf_s > 0.7:
            reasons.append("Predicted high suitability for your profile")
        if not reasons:
            reasons.append("Good overall match for your travel preferences")
        return reasons[:4]
