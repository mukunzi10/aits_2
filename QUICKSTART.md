# AITS Quick Start Guide

## System Overview

**AI-Driven Personalized Travel Recommendation System for Rwanda**

A complete Flask REST API with an admin dashboard for managing tourism attractions and recommendations powered by hybrid AI (Content-Based + Random Forest + K-Nearest Neighbors).

---

## Prerequisites

- Windows 10/11 PowerShell
- Python 3.8+ (installed via Microsoft Store or python.org)
- Virtual environment (venv)

---

## Installation & Setup

### 1. Navigate to Project Directory
```powershell
cd c:\Users\Musanze\Downloads\aits_full
```

### 2. Activate Python Virtual Environment
```powershell
& .\venv\Scripts\Activate.ps1
```

✅ You should see `(venv)` prefix in your terminal

### 3. Install Dependencies
```powershell
pip install -r backend/requirements.txt
```

**Key Packages:**
- Flask 3.1.3 - Web framework
- SQLAlchemy 2.0.49 - Database ORM
- Flask-JWT-Extended 4.7.1 - JWT authentication
- bcrypt 5.0.0 - Password hashing
- scikit-learn 1.8.0 - ML models

---

## Running the System

### Option 1: Start Backend API Only
```powershell
cd backend
python api.py
```

**Output:**
```
INFO:recommender:Ready. Attractions: 19
 * Running on http://127.0.0.1:5000
```

✅ API is now accessible at `http://127.0.0.1:5000`

### Option 2: Open Admin Dashboard in Browser

1. **Login Page**
   ```
   Open: file:///c:/Users/Musanze/Downloads/aits_full/frontend/admin-login.html
   ```
   
   **Credentials:**
   - Email: `admin@aits.rw`
   - Password: `admin123`

2. **Admin Dashboard**
   After login, you'll be redirected to the dashboard with 4 tabs:
   - **Analytics** - View system statistics
   - **Attractions** - Manage attraction database
   - **Model** - Retrain AI or upload new datasets
   - **Audit** - View admin action history

### Option 3: Open Tourist Chatbot
```
Open: file:///c:/Users/Musanze/Downloads/aits_full/frontend/index.html
```

This is the public-facing chatbot interface for getting travel recommendations.

---

## Testing the API

### Test 1: Health Check
```powershell
curl -X GET http://127.0.0.1:5000/health
# Response: {"status":"ok","timestamp":"2026-04-13T15:40:00"}
```

### Test 2: Admin Login (Get JWT Token)
```powershell
$login = Invoke-WebRequest -Uri "http://127.0.0.1:5000/admin/login" `
  -Method POST `
  -ContentType "application/json" `
  -Body '{"email":"admin@aits.rw","password":"admin123"}'

$token = ($login.Content | ConvertFrom-Json).access_token
Write-Host "Token: $token"
```

### Test 3: View Analytics
```powershell
Invoke-WebRequest -Uri "http://127.0.0.1:5000/admin/analytics" `
  -Headers @{"Authorization"="Bearer $token"} | Select-Object -ExpandProperty Content
```

### Test 4: List Attraction Versions
```powershell
Invoke-WebRequest -Uri "http://127.0.0.1:5000/admin/dataset/versions" `
  -Headers @{"Authorization"="Bearer $token"} | Select-Object -ExpandProperty Content
```

### Test 5: Get Recommendations
```powershell
$pref = @{
  "budget_level"="moderate"
  "travel_style"="cultural"
  "group_type"="family"
  "activities"=@("hiking", "cultural_sites")
} | ConvertTo-Json

Invoke-WebRequest -Uri "http://127.0.0.1:5000/recommend" `
  -Method POST `
  -ContentType "application/json" `
  -Body $pref | Select-Object -ExpandProperty Content
```

---

## API Endpoints Summary

### Public Endpoints (No Auth Required)

| Endpoint | Method | Purpose |
|----------|--------|---------|
| `/health` | GET | System health status |
| `/attractions` | GET | List all attractions |
| `/metadata` | GET | Model info (R², features) |
| `/recommend` | POST | Get recommendations |
| `/feedback` | POST | Submit rating/comment |

### Admin Endpoints (JWT Required)

| Endpoint | Method | Purpose |
|----------|--------|---------|
| `/admin/login` | POST | Get JWT token |
| `/admin/analytics` | GET | Dashboard statistics |
| `/admin/audit` | GET | Admin action history |
| `/admin/attractions` | POST | Create new attraction |
| `/admin/attractions/<id>` | PUT | Update attraction |
| `/admin/attractions/<id>` | DELETE | Remove attraction |
| `/admin/dataset/versions` | GET | List all versions |
| `/admin/dataset/upload` | POST | Upload new version |
| `/admin/dataset/activate/<id>` | POST | Activate version |
| `/admin/analytics/export` | GET | Export CSV report |
| `/admin/model/retrain` | POST | Retrain AI model |

---

## Database Information

### Location
```
instance/aits.db
```

### Tables

1. **admin_users** - Admin accounts with passwords
   - admin_id, email, password_hash, role, is_active, last_login

2. **user_sessions** - Tourist sessions
   - session_id, user_type, session_start, ip_address, device_type

3. **feedback_records** - User ratings and comments
   - feedback_id, session_id, rating, comment_text, submitted_at

4. **audit_logs** - Admin action history
   - log_id, actor_id, action, entity_type, timestamp, ip_address

5. **dataset_versions** - Track attraction dataset versions
   - version_id, version_name, file_path, record_count, is_active

---

## Key Files

### Backend
- **api.py** - Main Flask API with all endpoints
- **recommender.py** - Hybrid AI recommendation engine
- **nlp_extractor.py** - Natural language preference parsing
- **train_model.py** - Model training pipeline
- **requirements.txt** - Python dependencies

### Frontend
- **index.html** - Tourist chatbot interface
- **admin-login.html** - Admin authentication
- **admin.html** - Admin dashboard

### Models
- **models/attraction_profiles.json** - 19 Rwandan attractions
- **models/model_metadata.json** - Model evaluation metrics
- **models/datasets/** - Dataset versions directory

---

## Troubleshooting

### Issue: "Port 5000 already in use"
```powershell
taskkill /f /im python.exe
# Then restart api.py
```

### Issue: "ModuleNotFoundError"
```powershell
# Ensure venv is activated
& .\venv\Scripts\Activate.ps1
pip install -r backend/requirements.txt
```

### Issue: "Unauthorized" errors in admin panel
```powershell
# Verify JWT token is stored in localStorage
# Check browser dev tools: F12 > Application > Local Storage
# Token should be under key: "aits_token"
```

### Issue: "Database locked"
```powershell
# SQLite locks when multiple processes access it
taskkill /f /im python.exe
# Wait 2 seconds, then restart api.py
```

---

## Admin Dashboard Usage

### Adding a New Attraction

1. Click **Attractions** tab
2. Click **+ Add Attraction** button
3. Fill in details:
   - Name: "Mount Volcanoes"
   - Description: "Dramatic volcanic landscape"
   - Category: "Nature"
   - Province: "Northern"
   - Cost: $100-200 USD
4. Click **Save** button
5. Attraction is added to database and attraction_profiles.json

### Creating a Dataset Version

1. Click **Model** tab
2. Click **Choose File** under "Upload New Dataset"
3. Select a JSON file with attractions (same format as attraction_profiles.json)
4. Click **Upload**
5. New version appears in versions table
6. Click **Activate** to make it the active dataset

### Exporting Analytics Report

1. Click **Analytics** tab
2. Click **Export Report** button (bottom right)
3. CSV file downloads with:
   - Summary statistics
   - Recent user feedback
   - Complete audit log
4. Open in Excel or Google Sheets

### Viewing Audit Log

1. Click **Audit** tab
2. See all admin actions with:
   - Action type (login, create_attraction, etc.)
   - Entity modified
   - Timestamp (ISO format)
   - Admin who performed action (first 8 chars)
   - IP address source

---

## Performance Metrics

| Metric | Value |
|--------|-------|
| Model Accuracy (R²) | 0.752 |
| Avg API Response Time | < 500ms |
| Recommendations per Query | 5-6 |
| Supported Attractions | 19 |
| Audit Log Entries | Growing |
| Database Size | < 10MB |

---

## Architecture Overview

```
┌─────────────────────────────────────────────────────────────┐
│                        Tourism Dataset                      │
│              (attraction_profiles.json - 19 items)         │
└────────────────────────┬────────────────────────────────────┘
                         │
                         ▼
┌─────────────────────────────────────────────────────────────┐
│                    AI Engine (Memory)                        │
│   Hybrid: CBF (55%) + RF (25%) + KNN (20%)                 │
│           R² = 0.752, 27 features, 500 estimators           │
└────────────────────────┬────────────────────────────────────┘
                         │
                         ▼
┌─────────────────────────────────────────────────────────────┐
│                    Flask REST API                            │
│                   16 Endpoints Total                         │
│  Public (5) + Admin (6) + Sessions (3) + Utils (2)         │
└────────────────────────┬────────────────────────────────────┘
         ▲               │               ▲
         │               ▼               │
    ┌────────────────────────────────────────┐
    │    SQLite Database (instance/aits.db)  │
    │                                        │
    │  • admin_users      (1 record)        │
    │  • user_sessions    (N records)        │
    │  • feedback_records (N records)        │
    │  • audit_logs       (N records)        │
    │  • dataset_versions (0+ records)      │
    └────────────────────────────────────────┘
         ▲                               ▲
         │                               │
┌────────┴──────────────┐    ┌──────────┴──────────┐
│  Admin Dashboard      │    │  Tourist Chatbot     │
│  (admin.html)         │    │  (index.html)        │
│                       │    │                      │
│  • Analytics tab      │    │  • Preference form   │
│  • Attractions tab    │    │  • Recommendation    │
│  • Model tab          │    │    cards             │
│  • Audit tab          │    │  • Rating/Feedback   │
└───────────────────────┘    └──────────────────────┘
```

---

## Support & Documentation

| Document | Purpose |
|----------|---------|
| [SRS.md](SRS.md) | Complete requirements specification |
| [API_ENDPOINTS.md](API_ENDPOINTS.md) | Detailed endpoint documentation |
| [IMPLEMENTATION_STATUS.md](IMPLEMENTATION_STATUS.md) | Implementation checklist & testing results |
| README.md | Project overview |

---

## Quick Links

- 🏠 **Admin Dashboard**: file:///c:/Users/Musanze/Downloads/aits_full/frontend/admin-login.html
- 💬 **Tourist Chatbot**: file:///c:/Users/Musanze/Downloads/aits_full/frontend/index.html
- 🔌 **API Health**: http://127.0.0.1:5000/health (when running)
- 📊 **Database**: `c:\Users\Musanze\Downloads\aits_full\instance\aits.db`

---

## Stopping the System

```powershell
# In the terminal running api.py
Ctrl+C

# Or kill the process
taskkill /f /im python.exe
```

---

## Next Steps

1. ✅ Run backend API
2. ✅ Access admin dashboard
3. ✅ Test all endpoints
4. ✅ Upload a new attraction dataset
5. ✅ Export analytics report
6. ✅ Review implementation status
7. 🚀 Deploy to production (MySQL + HTTPS)

---

**System Status:** ✅ Production-Ready (Needs Infrastructure)  
**Last Updated:** 2026-04-13  
**Version:** 1.0
