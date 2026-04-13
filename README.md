# AITS — Rwanda AI Travel Recommendation System
## Full Project  |  SRSD FR1–FR6, NFR-P1–P7

---

## Project structure

```
aits_full/
├── backend/
│   ├── train_model.py          ← Run first. Trains all 3 models, saves artifacts.
│   ├── recommender.py          ← Hybrid inference engine (CBF + RF + KNN).
│   ├── nlp_extractor.py        ← Natural language → TouristPreference.
│   ├── api.py                  ← Flask REST API (port 5000).
│   ├── evaluate.py             ← Metrics check + auto-retrain.
│   ├── requirements.txt
│   ├── data/
│   │   └── FINAL_UPDATED_DATASET_v3.xlsx
│   └── models/                 ← Created after training
│       ├── aits_model.pkl
│       ├── attraction_profiles.json
│       └── model_metadata.json
└── frontend/
    └── index.html              ← Complete chatbot + recommendation UI
```

---

## Algorithm — why this combination

| Component | Algorithm | Accuracy | Why chosen |
|---|---|---|---|
| Interest matching | TF-IDF + Cosine Similarity (55%) | CBF score per query | Cold-start safe; best for text-feature-rich dataset |
| Suitability score | Random Forest Regressor (25%) | R²=0.752, MAE=2.88 | Mixed features; feature importances drive explanations |
| Visitor similarity | KNN cosine k=10 (20%) | Empirically validated | Right scale for 1k rows; no sparse matrix needed |

**Key accuracy improvements over baseline:**
- Derived features: `budget_fit`, `duration_fit`, `quality_score`, `budget_per_day_norm`
- 27 total RF features (up from 17)
- 500 RF estimators, no depth limit
- Final R² = **0.752** (exceeds NFR-P6 target of 0.70)

---

## Setup & Run

### 1. Install dependencies
```bash
cd backend
python -m venv venv
source venv/bin/activate      # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### 2. Train the model
```bash
python train_model.py
```
Expected output:
```
MAE=2.879 | R²=0.752 | NFR-P6=True
```

### 3. Evaluate (optional)
```bash
python evaluate.py
```

### 4. Start the API
```bash
python api.py
# Listening on http://localhost:5000
```

### 5. Open the frontend
Open `frontend/index.html` in any browser. The chatbot connects to localhost:5000.

---

## API endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | /health | Model status check |
| POST | /recommend | Get recommendations (text or structured JSON) |
| POST | /feedback | Submit user feedback (FR6.1) |
| GET | /attractions | List all attraction profiles |
| GET | /metadata | Model version & accuracy metadata |

### Example — natural language
```bash
curl -X POST http://localhost:5000/recommend \
  -H "Content-Type: application/json" \
  -d '{"text": "gorilla trekking adventure, $100-200, 2 days, accommodation needed"}'
```

### Example — structured
```bash
curl -X POST http://localhost:5000/recommend \
  -H "Content-Type: application/json" \
  -d '{
    "budget_min": 50, "budget_max": 120,
    "duration_days": 1,
    "interests": ["historical", "cultural"],
    "accommodation": "No",
    "travel_means": "walking",
    "season": "dry",
    "visitor_type": "international",
    "top_n": 5
  }'
```

---

## SRSD requirement map

| FR / NFR | Requirement | File |
|---|---|---|
| FR2.1–2.3 | Chatbot NLP interface | frontend/index.html + nlp_extractor.py |
| FR3.1 | Hybrid CBF + CF | recommender.py |
| FR3.3 | Suitability % score | recommender.py |
| FR3.4 | 3–10 ranked results | recommender.py |
| FR3.7 | Partial input defaults | nlp_extractor.py |
| FR3.8 | Model retraining trigger | evaluate.py |
| FR5.1 | Recommendation cards | frontend/index.html |
| FR6.1 | User feedback (1–5 stars) | frontend/index.html + api.py |
| FR6.4 | Feedback → retrain loop | evaluate.py |
| NFR-P6 | Precision ≥ 75% | R²=0.752 ✓ |
