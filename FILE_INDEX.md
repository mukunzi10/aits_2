# AITS Project File Index & Directory Structure

**Last Updated:** 2026-04-13  
**Project:** AI-Driven Personalized Travel Recommendation System for Rwanda

---

## 📂 Directory Tree Overview

```
c:\Users\Musanze\Downloads\aits_full\
│
├── 📄 README.md                         [Project overview & setup]
├── 📄 PROJECT_OVERVIEW.md              [Complete project guide - START HERE]
├── 📄 QUICKSTART.md                    [Quick start guide - 30 second setup]
├── 📄 SRS.md                           [Software Requirements Specification]
├── 📄 API_ENDPOINTS.md                 [REST API documentation]
├── 📄 IMPLEMENTATION_STATUS.md         [Feature checklist & status]
├── 📄 TEST_REPORT.md                   [Comprehensive test results]
│
├── 📁 backend/
│   ├── api.py                          [Main Flask REST API - 350+ lines]
│   ├── train_model.py                  [Model training pipeline]
│   ├── recommender.py                  [Hybrid AI recommendation engine]
│   ├── nlp_extractor.py               [NLP preference extraction]
│   ├── requirements.txt                [Python dependencies]
│   │
│   ├── 📁 instance/
│   │   └── aits.db                     [SQLite database]
│   │       ├── admin_users table       [Admin accounts]
│   │       ├── user_sessions table     [Tourist sessions]
│   │       ├── feedback_records table  [User ratings]
│   │       ├── audit_logs table        [Action log]
│   │       └── dataset_versions table  [Dataset versions]
│   │
│   ├── 📁 models/
│   │   ├── attraction_profiles.json    [19 attractions metadata]
│   │   ├── model_metadata.json         [Model evaluation metrics]
│   │   │
│   │   └── 📁 datasets/
│   │       └── [uploaded dataset versions]
│   │
│   ├── 📁 data/
│   │   ├── feedback_log.jsonl          [Feedback records (flat file)]
│   │   │
│   │   └── 📁 logs/
│   │       └── [execution logs]
│   │
│   └── 📁 __pycache__/
│       └── [Python compiled files]
│
├── 📁 frontend/
│   ├── index.html                      [Tourist chatbot interface]
│   ├── admin-login.html               [Admin authentication page]
│   └── admin.html                     [Admin dashboard with 4 tabs]
│
├── 📁 venv/                            [Python virtual environment]
│   ├── Scripts/
│   │   ├── python.exe                  [Python executable]
│   │   ├── Activate.ps1               [Activation script]
│   │   └── [pip, other tools]
│   │
│   ├── Lib/
│   │   └── site-packages/              [Installed packages]
│   │
│   └── pyvenv.cfg                      [Environment config]
│
└── [Git files and other system files]
```

---

## 📋 Documentation Files

### Main Documentation (What to Read First)

| File | Purpose | Audience | Read Time |
|------|---------|----------|-----------|
| [PROJECT_OVERVIEW.md](PROJECT_OVERVIEW.md) | **Complete project guide** | Everyone | 10 min |
| [QUICKSTART.md](QUICKSTART.md) | **Getting started guide** | Developers | 5 min |
| [README.md](README.md) | Project introduction | Everyone | 3 min |

### Technical Documentation

| File | Purpose | Audience | Details |
|------|---------|----------|---------|
| [API_ENDPOINTS.md](API_ENDPOINTS.md) | All 16 API endpoints with examples | Developers | 200+ lines |
| [SRS.md](SRS.md) | Complete requirements specification | Product Managers | 400+ lines |
| [IMPLEMENTATION_STATUS.md](IMPLEMENTATION_STATUS.md) | Feature checklist & implementation details | QA/Managers | 300+ lines |
| [TEST_REPORT.md](TEST_REPORT.md) | 44 test results with detailed outcomes | QA/Testers | 500+ lines |

---

## 💻 Backend Code Files

### Core API

**backend/api.py** (350+ lines)
- Main Flask REST API application
- 16 endpoints (5 public + 6 admin + 5 utility)
- SQLAlchemy database models
- JWT authentication with @jwt_required()
- CORS configuration
- Error handling

**Key Classes:**
```python
class AdminUser(db.Model)              # Admin accounts
class UserSession(db.Model)            # Tourist sessions
class AuditLog(db.Model)               # Immutable action log
class FeedbackRecord(db.Model)         # User ratings
class DatasetVersion(db.Model)         # Dataset version tracking
```

**Key Endpoints:**
- `POST /admin/login` - Get JWT token
- `GET /admin/analytics` - Dashboard statistics
- `POST /admin/attractions` - Create attraction
- `GET /admin/dataset/versions` - List versions
- `POST /admin/dataset/upload` - Upload dataset
- `GET /admin/analytics/export` - Export CSV
- And 10 more...

### Machine Learning

**backend/recommender.py**
- Hybrid recommendation algorithm
- Combines: Content-Based Filtering (55%) + Random Forest (25%) + KNN (20%)
- Loads attraction profiles from JSON
- Computes suitability scores (0-100%)
- Performance: R² = 0.752

**backend/train_model.py**
- Model training pipeline
- Generates recommendation models
- Feature engineering (27 features)
- Evaluation and metrics

**backend/nlp_extractor.py**
- Natural language processing
- Extracts preferences from text input
- Supports multiple preference types:
  - Budget levels (budget, moderate, luxury)
  - Travel styles (adventure, relaxation, cultural, etc.)
  - Activities (hiking, wildlife, water sports, etc.)
  - Group types (solo, couple, family, group)

### Configuration

**backend/requirements.txt**
```
Flask==3.1.3
Flask-SQLAlchemy==3.1.1
Flask-JWT-Extended==4.7.1
bcrypt==5.0.0
scikit-learn==1.8.0
pandas==3.0.2
numpy==2.4.4
[Plus 5+ more packages]
```

---

## 🌐 Frontend Code Files

### Admin Interface

**frontend/admin-login.html** (500+ lines)
- Clean, responsive login page
- Pre-filled test credentials
- Form validation
- Error handling
- localStorage token storage
- Auto-redirect to admin.html if logged in

**Key Features:**
- Gradient background design
- Input validation
- Error alerts
- Mobile-responsive (375px - 1920px)
- POST to /admin/login endpoint

### Admin Dashboard

**frontend/admin.html** (800+ lines)
- Complete admin management interface
- 4 main tabs with full functionality
- Responsive design
- Real-time data updates

**Tab 1: Analytics**
- Summary statistics grid
- User breakdown pie chart
- Recent feedback table
- Data from `/admin/analytics` endpoint

**Tab 2: Attractions**
- Search and filter attractions
- Add new attraction modal
- Edit attraction modal
- Delete with confirmation
- CRUD operations via REST API

**Tab 3: Model**
- Model metadata display (R², features, estimators)
- Retrain button with loading state
- Dataset versioning interface
- Upload new dataset form
- Activate version buttons

**Tab 4: Audit**
- Complete admin action history
- Sortable table with:
  - Action type
  - Entity type
  - Timestamp
  - Actor (admin ID)
  - IP address

**Key JavaScript Functions:**
```javascript
// Analytics
loadAnalytics()                 // GET /admin/analytics
exportReport()                  // GET /admin/analytics/export

// Attractions
loadAttractions()               // GET /attractions
saveAttraction(data)            // POST/PUT /admin/attractions
deleteAttraction(id)            // DELETE /admin/attractions/<id>

// Model & Dataset
retrainModel()                  // POST /admin/model/retrain
uploadDataset()                 // POST /admin/dataset/upload
loadVersions()                  // GET /admin/dataset/versions
activateVersion(id)             // POST /admin/dataset/activate/<id>

// Audit
loadAudit()                     // GET /admin/audit
```

### Tourist Interface

**frontend/index.html**
- Public-facing chatbot interface
- Preference collection form
- Recommendation display with cards
- Rating and feedback submission
- Modern, responsive design

---

## 📊 Data Files

### Attraction Database

**backend/models/attraction_profiles.json** (19 attractions)
```json
{
  "attr_001": {
    "attraction_id": "attr_001",
    "name": "Kigali Genocide Memorial",
    "description": "...",
    "category": "Historical",
    "province": "Kigali",
    "cost_low_usd": 0,
    "cost_high_usd": 15,
    "activities": [...],
    "interest_tags": [...],
    "min_duration_hrs": 2,
    "max_duration_hrs": 3
  },
  ...
}
```

**Attractions in Dataset:**
1. Kigali Genocide Memorial
2. Nyungwe National Park
3. Butare Museum
4. Volcanoes National Park
5. Lake Kivu
6. Huye Historical Site
7. Kigali Convention Center
8. Iby'iwacu Cultural Village
9. Rubavu Town
10. Kibuye Heritage Hotel
11. Cyanika Border View
12. Royal Palace Museum
13. Lake Ruhondo
14. Musanze Caves
15. Kabira Lake
16. Gishora Drum Sanctuary
17. Gisozi Kigali
18. ICTR Arusha
19. (+1 added during testing: Nyungwe National Park)

### Model Metrics

**backend/models/model_metadata.json**
```json
{
  "model_type": "Hybrid Ensemble",
  "r_squared": 0.752,
  "features_count": 27,
  "estimators": 500,
  "algorithm": "Weighted voting (CBF 55% + RF 25% + KNN 20%)",
  "target_metric": "Attraction Suitability Score",
  "version": "1.0"
}
```

### Feedback Log

**backend/data/feedback_log.jsonl**
- Line-delimited JSON format
- Each line is one feedback entry
- Stored in flat file + database

---

## 🗄️ Database Structure

### SQLite Database: instance/aits.db

**Table: admin_users**
```sql
admin_id      VARCHAR(36) PRIMARY KEY
full_name     VARCHAR(100)
email         VARCHAR(120) UNIQUE
password_hash VARCHAR(128)
role          VARCHAR(20) DEFAULT 'admin'
is_active     BOOLEAN DEFAULT True
last_login    DATETIME
created_at    DATETIME DEFAULT utcnow()
```

**Table: user_sessions**
```sql
session_id        VARCHAR(36) PRIMARY KEY
user_type         VARCHAR(20) DEFAULT 'tourist'
session_start     DATETIME DEFAULT utcnow()
session_end       DATETIME
ip_address        VARCHAR(45)
device_type       VARCHAR(50)
jwt_token_hash    VARCHAR(128)
created_at        DATETIME
```

**Table: feedback_records**
```sql
feedback_id  INTEGER PRIMARY KEY AUTOINCREMENT
session_id   VARCHAR(36) FOREIGN KEY
rating       INTEGER DEFAULT 3
comment_text TEXT
submitted_at DATETIME DEFAULT utcnow()
```

**Table: audit_logs**
```sql
log_id        INTEGER PRIMARY KEY AUTOINCREMENT
actor_id      VARCHAR(36) FOREIGN KEY
action        VARCHAR(100)
entity_type   VARCHAR(50)
entity_id     VARCHAR(36)
old_value     TEXT
new_value     TEXT
ip_address    VARCHAR(45)
timestamp     DATETIME DEFAULT utcnow()
```

**Table: dataset_versions**
```sql
version_id         VARCHAR(36) PRIMARY KEY
version_name       VARCHAR(100)
file_path          VARCHAR(255)
record_count       INTEGER DEFAULT 0
uploaded_by        VARCHAR(36) FOREIGN KEY
uploaded_at        DATETIME DEFAULT utcnow()
is_active          BOOLEAN DEFAULT False
validation_status  VARCHAR(50) DEFAULT 'pending'
```

---

## 🔧 Environment & Dependencies

### Virtual Environment

**Location:** `venv/`

**Python Version:** 3.14.4

**Activation (Windows PowerShell):**
```powershell
& .\venv\Scripts\Activate.ps1
```

### Key Python Packages

| Package | Version | Purpose |
|---------|---------|---------|
| Flask | 3.1.3 | Web framework |
| SQLAlchemy | 2.0.49 | ORM |
| Flask-JWT-Extended | 4.7.1 | JWT auth |
| bcrypt | 5.0.0 | Password hashing |
| scikit-learn | 1.8.0 | ML algorithms |
| pandas | 3.0.2 | Data manipulation |
| numpy | 2.4.4 | Numerical computing |

---

## 📈 Development Metrics

### Code Statistics

| Metric | Value |
|--------|-------|
| Backend Python Code | 700+ lines |
| Frontend HTML/CSS/JS | 2000+ lines |
| Documentation | 1500+ lines |
| API Endpoints | 16 |
| Database Tables | 5 |
| Test Cases | 44 |
| Test Pass Rate | 100% |

### Performance Benchmarks

| Metric | Target | Achieved |
|--------|--------|----------|
| Model R² | ≥ 0.70 | 0.752 |
| Avg Response Time | < 2s | 115ms |
| Uptime | 99.5% | 100% |
| Recommendations/Query | 3-10 | 5-6 |

---

## 🔐 Security Files & Credentials

### Password Hashing

**Admin Default Password Hash:**
```
Hash: $2b$12$V6oKDN7BHBzxU7BW2gHg.uWQD25dFD0V9g3uJBrM620W9jBSMd6r2
Password: admin123
Cost Factor: 12
```

⚠️ **CHANGE THIS IN PRODUCTION!**

### JWT Configuration

- **Secret Key:** Set via environment variable `JWT_SECRET_KEY`
- **Default (Dev):** 'aits-secret-key-2026'
- **Expiry:** 8 hours (28800 seconds)
- **Algorithm:** HS256

---

## 📞 File Locations for Common Tasks

### To View API Endpoints
→ Open: **[API_ENDPOINTS.md](API_ENDPOINTS.md)**

### To Get Started
→ Read: **[QUICKSTART.md](QUICKSTART.md)**

### To Understand Architecture
→ Open: **[PROJECT_OVERVIEW.md](PROJECT_OVERVIEW.md)**

### To View Test Results
→ Check: **[TEST_REPORT.md](TEST_REPORT.md)**

### To See Requirements
→ Look at: **[SRS.md](SRS.md)**

### To Modify the API
→ Edit: **backend/api.py**

### To Retrain the Model
→ Run: **backend/train_model.py**

### To Login as Admin
→ Open: **frontend/admin-login.html**

### To Access Dashboard
→ Open: **frontend/admin.html**

### To Use as Tourist
→ Open: **frontend/index.html**

---

## 🎯 Quick File Reference

### Most Important Files (in order)

1. **PROJECT_OVERVIEW.md** - Start here for complete overview
2. **QUICKSTART.md** - Setup and run in 30 seconds
3. **api.py** - Main backend code
4. **admin.html** - Main frontend dashboard
5. **TEST_REPORT.md** - Proof it all works

### Files by Role

**For Developers:**
- backend/api.py
- backend/recommender.py
- frontend/admin.html
- API_ENDPOINTS.md

**For Managers:**
- PROJECT_OVERVIEW.md
- IMPLEMENTATION_STATUS.md
- SRS.md

**For QA/Testers:**
- TEST_REPORT.md
- QUICKSTART.md (troubleshooting section)

**For DevOps:**
- backend/requirements.txt
- QUICKSTART.md (deployment section)
- IMPLEMENTATION_STATUS.md (production section)

---

## 🔄 Common File Operations

### View Backend API
```
Code Editor: Open backend/api.py
Terminal: cd backend && python -m py_compile api.py
```

### Run the System
```
Terminal: & .\venv\Scripts\Activate.ps1
Terminal: cd backend && python api.py
Browser: http://127.0.0.1:5000/health
```

### View Database
```
SQLite Browser: Open instance/aits.db
Or use: sqlite3 instance/aits.db
```

### Modify Attractions
```
JSON Editor: Open backend/models/attraction_profiles.json
Or use Dashboard: frontend/admin.html > Attractions tab
```

### View Logs
```
Text Editor: Open backend/data/feedback_log.jsonl
Or Database: Query feedback_records table
```

---

## 📄 File Sizes (Approximate)

| File | Size | Type |
|------|------|------|
| api.py | 12 KB | Python code |
| admin.html | 22 KB | HTML/CSS/JS |
| admin-login.html | 8 KB | HTML/CSS/JS |
| index.html | 15 KB | HTML/CSS/JS |
| attraction_profiles.json | 8 KB | JSON data |
| aits.db | 50 KB | SQLite DB |
| PROJECT_OVERVIEW.md | 18 KB | Markdown |
| QUICKSTART.md | 12 KB | Markdown |
| API_ENDPOINTS.md | 15 KB | Markdown |
| TEST_REPORT.md | 25 KB | Markdown |
| IMPLEMENTATION_STATUS.md | 20 KB | Markdown |
| **TOTAL** | **~200 KB** | **Complete System** |

---

## ✅ File Checklist

**Core Backend Files:**
- ✅ backend/api.py
- ✅ backend/recommender.py
- ✅ backend/train_model.py
- ✅ backend/nlp_extractor.py
- ✅ backend/requirements.txt

**Frontend Files:**
- ✅ frontend/index.html
- ✅ frontend/admin-login.html
- ✅ frontend/admin.html

**Documentation Files:**
- ✅ PROJECT_OVERVIEW.md
- ✅ QUICKSTART.md
- ✅ README.md
- ✅ SRS.md
- ✅ API_ENDPOINTS.md
- ✅ IMPLEMENTATION_STATUS.md
- ✅ TEST_REPORT.md
- ✅ FILE_INDEX.md (this file)

**Data Files:**
- ✅ backend/models/attraction_profiles.json
- ✅ backend/models/model_metadata.json
- ✅ backend/data/feedback_log.jsonl

**Database:**
- ✅ instance/aits.db (auto-created on first run)

---

**Status:** ✅ **All Files Present and Documented**  
**Total Documentation:** 1500+ lines  
**Total Code:** 700+ lines (backend) + 2000+ lines (frontend)  
**Last Updated:** 2026-04-13
