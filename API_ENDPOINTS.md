# AITS API Endpoints Documentation

## Base URL
`http://localhost:5000`

---

## Public Endpoints (No Authentication Required)

### 1. Health Check
```
GET /health
```
Returns system status and model information.

**Response:**
```json
{
  "status": "ok",
  "model": "aits_model.pkl",
  "timestamp": "2026-04-13T15:30:00.000000"
}
```

---

### 2. Get Recommendations
```
POST /recommend
Content-Type: application/json
```

**Request (Natural Language):**
```json
{
  "text": "gorilla trekking adventure, $100-200, 2 days, accommodation needed"
}
```

**Request (Structured):**
```json
{
  "budget_min": 50,
  "budget_max": 200,
  "duration_days": 2,
  "interests": ["wildlife", "adventure"],
  "accommodation": "Yes",
  "season": "dry",
  "top_n": 5
}
```

**Response:**
```json
{
  "session_id": "a1b2c3d4",
  "recommendations": [
    {
      "rank": 1,
      "name": "Volcanoes National Park",
      "province": "Northern Province",
      "category": "Wildlife",
      "suitability_score": 92,
      "cost_low_usd": 100,
      "cost_high_usd": 150,
      "description": "...",
      "activities": ["Gorilla trekking", "Hiking"],
      "cbf_score": 85,  // Content-based filtering
      "rf_score": 90,   // Random Forest regressor
      "knn_score": 95,  // KNN similarity
      "matched_reasons": ["Perfect budget match", "Weather suitable"]
    }
  ],
  "total_results": 5,
  "disclaimer": "AI-generated suggestions only. Not guaranteed travel plans."
}
```

---

### 3. Submit Feedback
```
POST /feedback
Content-Type: application/json
```

**Request:**
```json
{
  "session_id": "a1b2c3d4",
  "rating": 4,
  "comment": "Very helpful recommendations!"
}
```

**Response:**
```json
{
  "status": "ok",
  "message": "Feedback recorded. Thank you!"
}
```

---

### 4. Get All Attractions
```
GET /attractions
```

**Response:**
```json
{
  "count": 18,
  "attractions": [
    {
      "attraction_id": "vol_001",
      "name": "Volcanoes National Park",
      "category": "Wildlife",
      "province": "Northern Province",
      "cost_low_usd": 100,
      "cost_high_usd": 150,
      ...
    }
  ]
}
```

---

### 5. Get Model Metadata
```
GET /metadata
```

**Response:**
```json
{
  "model_id": "aits-v1.0",
  "version": "1.0",
  "training_date": "2026-04-13",
  "r2_score": 0.752,
  "precision_at_k": 0.82,
  "total_features": 27
}
```

---

## Protected Endpoints (JWT Authentication Required)

### Authentication
All protected endpoints require the `Authorization` header with a JWT token:
```
Authorization: Bearer <access_token>
```

---

### 6. Admin Login
```
POST /admin/login
Content-Type: application/json
```

**Request:**
```json
{
  "email": "admin@aits.rw",
  "password": "admin123"
}
```

**Response:**
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "user": {
    "admin_id": "550e8400-e29b",
    "full_name": "Default Admin",
    "email": "admin@aits.rw",
    "role": "admin"
  }
}
```

---

### 7. Get User Sessions (FR6.2)
```
GET /admin/sessions
Authorization: Bearer <token>
```

**Response:**
```json
{
  "sessions": [
    {
      "session_id": "a1b2c3d4",
      "user_type": "guest",
      "session_start": "2026-04-13T15:20:00",
      "ip_address": "192.168.1.100",
      "device_type": "Mozilla/5.0..."
    }
  ]
}
```

---

### 8. Get Audit Logs
```
GET /admin/audit
Authorization: Bearer <token>
```

**Response:**
```json
{
  "audit_logs": [
    {
      "log_id": 1,
      "actor_id": "550e8400-e29b",
      "action": "login",
      "entity_type": null,
      "timestamp": "2026-04-13T15:20:00",
      "ip_address": "192.168.1.100"
    }
  ]
}
```

---

### 9. Get Analytics Dashboard (FR6.3)
```
GET /admin/analytics
Authorization: Bearer <token>
```

**Response:**
```json
{
  "total_sessions": 42,
  "total_feedback": 15,
  "average_rating": 4.2,
  "total_attractions": 18,
  "user_type_breakdown": {
    "guest": 35,
    "tourist": 5,
    "local_traveler": 2
  },
  "recent_feedback": [
    {
      "session_id": "a1b2c3d4",
      "rating": 5,
      "comment": "Excellent recommendations!",
      "submitted": "2026-04-13T15:25:00"
    }
  ]
}
```

---

### 10. Update Attraction (FR4.4)
```
PUT /admin/attractions/<attraction_id>
Authorization: Bearer <token>
Content-Type: application/json
```

**Request:**
```json
{
  "name": "Volcanoes National Park",
  "description": "Home to mountain gorillas...",
  "category": "Wildlife",
  "province": "Northern Province",
  "cost_low_usd": 100,
  "cost_high_usd": 150
}
```

**Response:**
```json
{
  "message": "Attraction updated",
  "attraction": { ... }
}
```

---

### 11. Delete Attraction (FR4.4)
```
DELETE /admin/attractions/<attraction_id>
Authorization: Bearer <token>
```

**Response:**
```json
{
  "message": "Attraction deleted",
  "attraction_id": "vol_001"
}
```

---

### 12. Trigger Model Retraining (FR3.8)
```
POST /admin/model/retrain
Authorization: Bearer <token>
```

**Response:**
```json
{
  "message": "Model retraining initiated",
  "status": "success",
  "result": {
    "models_trained": 3,
    "r2_score": 0.752,
    "timestamp": "2026-04-13T15:30:00"
  }
}
```

---

## Error Responses

### 400 Bad Request
```json
{
  "error": "Email and password required"
}
```

### 401 Unauthorized
```json
{
  "error": "Invalid credentials"
}
```

### 404 Not Found
```json
{
  "error": "Attraction not found"
}
```

### 500 Internal Server Error
```json
{
  "error": "Internal server error message"
}
```

---

## Testing Examples

### Get Recommendations via curl
```bash
curl -X POST http://localhost:5000/recommend \
  -H "Content-Type: application/json" \
  -d '{"text": "gorilla trekking, $100-200, 2 days"}'
```

### Admin Login via curl
```bash
curl -X POST http://localhost:5000/admin/login \
  -H "Content-Type: application/json" \
  -d '{"email": "admin@aits.rw", "password": "admin123"}'
```

### Get Analytics via curl
```bash
curl -X GET http://localhost:5000/admin/analytics \
  -H "Authorization: Bearer <access_token>"
```

---

## SRSD Requirement Mapping

| Endpoint | SRSD Requirement | Module |
|----------|-----------------|--------|
| POST /recommend | FR3.1-3.8 | AI Recommendation Engine |
| POST /feedback | FR6.1-6.4 | Feedback & Session Management |
| GET /admin/analytics | FR6.3, NFR-U2 | Analytics & Reporting |
| PUT /admin/attractions | FR4.4 | Tourism Dataset Management |
| DELETE /admin/attractions | FR4.4 | Tourism Dataset Management |
| POST /admin/model/retrain | FR3.8 | Model Optimization |
| POST /admin/login | FR1.2-1.4 | User Management |
| GET /admin/audit | FR1.6, NFR-S5 | Audit & Security |

---

## Notes

- All timestamps are in ISO 8601 format
- JWT tokens expire after 8 hours (configurable)
- All admin actions are logged to the audit trail
- Feedback is stored in both flat file (data/feedback_log.jsonl) and database
- Database: SQLite (instance/aits.db) - easily switchable to MySQL
