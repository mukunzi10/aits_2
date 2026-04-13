"""
AITS — Flask REST API
SRSD §6.2, FR3.3, FR3.4, FR5.1, FR6.1, FR6.2
"""

import logging, json, uuid, os
from datetime import datetime, timedelta
from pathlib import Path
from flask import Flask, request, jsonify, send_from_directory
from flask_sqlalchemy import SQLAlchemy
from flask_jwt_extended import JWTManager, jwt_required, create_access_token, get_jwt_identity
from flask_mail import Mail, Message
from dataclasses import asdict
from recommender import AITSRecommender, TouristPreference
from nlp_extractor import extract_preferences
import bcrypt

logging.basicConfig(level=logging.INFO)
log    = logging.getLogger(__name__)

FRONTEND_DIR = Path(__file__).parent.parent / "frontend"
app    = Flask(__name__, static_folder=str(FRONTEND_DIR), static_url_path="")

def parse_duration(value):
    if not value:
        return None
    value = value.strip().lower()
    if value.endswith('h'):
        return timedelta(hours=int(value[:-1]))
    if value.endswith('m'):
        return timedelta(minutes=int(value[:-1]))
    if value.endswith('s'):
        return timedelta(seconds=int(value[:-1]))
    if value.endswith('d'):
        return timedelta(days=int(value[:-1]))
    try:
        return timedelta(seconds=int(value))
    except ValueError:
        return None

# Database config (use MySQL if DATABASE_URL or SQLALCHEMY_DATABASE_URI is set)
database_url = os.getenv('SQLALCHEMY_DATABASE_URI') or os.getenv('DATABASE_URL')
if not database_url:
    db_name = os.getenv('DB_NAME')
    if db_name:
        db_user = os.getenv('DB_USER', 'root')
        db_pass = os.getenv('DB_PASSWORD', '')
        db_host = os.getenv('DB_HOST', 'localhost')
        db_port = os.getenv('DB_PORT', '3306')
        database_url = f"mysql+pymysql://{db_user}:{db_pass}@{db_host}:{db_port}/{db_name}"
    else:
        database_url = 'sqlite:///aits.db'
if database_url.startswith('mysql://'):
    database_url = database_url.replace('mysql://', 'mysql+pymysql://', 1)
app.config['SQLALCHEMY_DATABASE_URI'] = database_url
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['JWT_SECRET_KEY'] = os.getenv('JWT_SECRET_KEY') or os.getenv('JWT_SECRET') or 'aits-secret-key-2026'
jwt_expires = parse_duration(os.getenv('JWT_EXPIRES_IN') or os.getenv('JWT_EXPIRES') or '8h')
if jwt_expires is not None:
    app.config['JWT_ACCESS_TOKEN_EXPIRES'] = jwt_expires

frontend_url = os.getenv('FRONTEND_URL')

# Email config (SRSD FR1.5)
app.config['MAIL_SERVER'] = os.getenv('EMAIL_HOST') or os.getenv('MAIL_SERVER')
app.config['MAIL_PORT'] = int(os.getenv('EMAIL_PORT') or os.getenv('MAIL_PORT') or '587')
app.config['MAIL_USE_TLS'] = os.getenv('MAIL_USE_TLS', 'True').lower() == 'true'
app.config['MAIL_USERNAME'] = os.getenv('EMAIL_USER') or os.getenv('MAIL_USERNAME')
app.config['MAIL_PASSWORD'] = os.getenv('EMAIL_PASS') or os.getenv('MAIL_PASSWORD')
app.config['MAIL_DEFAULT_SENDER'] = os.getenv('MAIL_DEFAULT_SENDER') or app.config.get('MAIL_USERNAME', 'noreply@aits.rw')

mail = Mail(app) if app.config.get('MAIL_SERVER') else None

db = SQLAlchemy(app)
jwt = JWTManager(app)

engine = AITSRecommender().load()

FEEDBACK_LOG = Path("data/feedback_log.jsonl")
FEEDBACK_LOG.parent.mkdir(exist_ok=True)

# Database Models (SRSD §8.1.1)
class AdminUser(db.Model):
    __tablename__ = 'admin_users'
    admin_id = db.Column(db.String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    full_name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(128), nullable=False)
    role = db.Column(db.String(20), default='admin')
    is_active = db.Column(db.Boolean, default=True)
    last_login = db.Column(db.DateTime)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class UserSession(db.Model):
    __tablename__ = 'user_sessions'
    session_id = db.Column(db.String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_type = db.Column(db.String(20), default='tourist')  # tourist, local_traveler, guest
    session_start = db.Column(db.DateTime, default=datetime.utcnow)
    session_end = db.Column(db.DateTime)
    ip_address = db.Column(db.String(45))  # Support IPv6
    device_type = db.Column(db.String(50))
    jwt_token_hash = db.Column(db.String(128))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class AuditLog(db.Model):
    __tablename__ = 'audit_logs'
    log_id = db.Column(db.Integer, primary_key=True)
    actor_id = db.Column(db.String(36), db.ForeignKey('admin_users.admin_id'))
    action = db.Column(db.String(100), nullable=False)
    entity_type = db.Column(db.String(50))
    entity_id = db.Column(db.String(36))
    old_value = db.Column(db.Text)
    new_value = db.Column(db.Text)
    ip_address = db.Column(db.String(45))
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)

class FeedbackRecord(db.Model):
    __tablename__ = 'feedback_records'
    feedback_id = db.Column(db.Integer, primary_key=True)
    session_id = db.Column(db.String(36), db.ForeignKey('user_sessions.session_id'))
    rating = db.Column(db.Integer, default=3)  # 1-5 stars
    comment_text = db.Column(db.Text)
    submitted_at = db.Column(db.DateTime, default=datetime.utcnow)

class DatasetVersion(db.Model):
    __tablename__ = 'dataset_versions'
    version_id = db.Column(db.String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    version_name = db.Column(db.String(100), nullable=False)
    file_path = db.Column(db.String(255), nullable=False)
    record_count = db.Column(db.Integer, default=0)
    uploaded_by = db.Column(db.String(36), db.ForeignKey('admin_users.admin_id'))
    uploaded_at = db.Column(db.DateTime, default=datetime.utcnow)
    is_active = db.Column(db.Boolean, default=False)
    validation_status = db.Column(db.String(50), default='pending')

# Create tables
with app.app_context():
    db.create_all()
    # Create default admin if none exists
    if AdminUser.query.count() == 0:
        admin_email = os.getenv('ADMIN_EMAIL', 'admin@aits.rw')
        admin_password = os.getenv('ADMIN_PASSWORD', 'admin123')
        admin_name = os.getenv('ADMIN_NAME', 'Default Admin')
        hashed = bcrypt.hashpw(admin_password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')
        admin = AdminUser(email=admin_email, password_hash=hashed, full_name=admin_name)
        db.session.add(admin)
        db.session.commit()
        print(f"Default admin created: {admin_email} / {admin_password}")

# CORS for frontend dev
@app.after_request
def cors(r):
    origin = request.headers.get('Origin', '*')
    r.headers["Access-Control-Allow-Origin"]  = origin if origin else "*"
    r.headers["Access-Control-Allow-Headers"] = "Content-Type, Authorization"
    r.headers["Access-Control-Allow-Methods"] = "GET,POST,PUT,DELETE,OPTIONS"
    r.headers["Access-Control-Allow-Credentials"] = "true"
    return r

@app.route("/options", methods=["OPTIONS"])
def options(): return jsonify({}), 200


# ── Serve frontend ────────────────────────────────────────────────────────
@app.get("/")
def serve_index():
    return send_from_directory(str(FRONTEND_DIR), "index.html")

@app.get("/admin")
def serve_admin():
    return send_from_directory(str(FRONTEND_DIR), "admin.html")

@app.get("/admin-login")
def serve_admin_login():
    return send_from_directory(str(FRONTEND_DIR), "admin-login.html")


@app.get("/health")
def health():
    return jsonify({"status":"ok","model":"aits_model.pkl","timestamp":datetime.now().isoformat()})


@app.post("/admin/login")
def admin_login():
    data = request.get_json(force=True, silent=True) or {}
    email = data.get('email')
    password = data.get('password')
    
    if not email or not password:
        return jsonify({"error": "Email and password required"}), 400
    
    user = AdminUser.query.filter_by(email=email, is_active=True).first()
    if not user or not bcrypt.checkpw(password.encode('utf-8'), user.password_hash.encode('utf-8')):
        # Log failed attempt (FR1.6)
        log.warning(f"Failed login attempt for {email} from {request.remote_addr}")
        return jsonify({"error": "Invalid credentials"}), 401
    
    # Update last login
    user.last_login = datetime.utcnow()
    db.session.commit()
    
    # Create JWT (FR1.4)
    access_token = create_access_token(identity=user.admin_id, expires_delta=None)  # 8 hours default
    
    # Log successful login
    audit = AuditLog(actor_id=user.admin_id, action="login", ip_address=request.remote_addr)
    db.session.add(audit)
    db.session.commit()
    
    return jsonify({
        "access_token": access_token,
        "user": {
            "admin_id": user.admin_id,
            "full_name": user.full_name,
            "email": user.email,
            "role": user.role
        }
    })


@app.post("/admin/create")  # Temporary endpoint to create initial admin
def create_admin():
    data = request.get_json()
    email = data.get('email')
    password = data.get('password')
    full_name = data.get('full_name', 'Admin User')
    
    if AdminUser.query.count() > 0:
        return jsonify({"error": "Admin already exists"}), 400
    
    hashed = bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')
    admin = AdminUser(email=email, password_hash=hashed, full_name=full_name)
    db.session.add(admin)
    db.session.commit()
    
    return jsonify({"message": "Admin created", "admin_id": admin.admin_id})


@app.post("/recommend")
def recommend():
    data  = request.get_json(force=True, silent=True) or {}
    pref  = extract_preferences(data["text"]) if "text" in data else TouristPreference(
        budget_min    = float(data.get("budget_min",0)),
        budget_max    = float(data.get("budget_max",200)),
        duration_days = int(data.get("duration_days",1)),
        interests     = data.get("interests",[]),
        accommodation = data.get("accommodation","No"),
        travel_means  = data.get("travel_means","walking"),
        season        = data.get("season","dry"),
        visitor_type  = data.get("visitor_type","international"),
        nationality   = data.get("nationality","Other"),
        raw_text      = data.get("raw_text",""),
    )
    top_n   = max(3, min(10, int(data.get("top_n",5))))
    results = engine.recommend(pref, top_n=top_n)
    session_id = str(uuid.uuid4())[:8]

    # Create session record (FR6.2)
    session = UserSession(
        session_id=session_id,
        user_type='guest',  # Since no auth
        ip_address=request.remote_addr,
        device_type=request.headers.get('User-Agent', '')[:50]
    )
    db.session.add(session)
    db.session.commit()

    return jsonify({
        "session_id":      session_id,
        "query":           asdict(pref),
        "total_results":   len(results),
        "recommendations": [asdict(r) for r in results],
        "disclaimer":      "AI-generated suggestions only. Not guaranteed travel plans.",
        "generated_at":    datetime.now().isoformat(),
    })


@app.post("/feedback")
def feedback():
    data = request.get_json(force=True, silent=True) or {}
    session_id = data.get("session_id","")
    rating = int(data.get("rating",3))
    comment = data.get("comment","")
    
    # Save to flat file (backward compatibility)
    entry = {
        "session_id": session_id,
        "rating": rating,
        "comment_text": comment,
        "submitted_at": datetime.now().isoformat(),
    }
    with open(FEEDBACK_LOG,"a") as f:
        f.write(json.dumps(entry)+"\n")
    
    # Also save to database (FR6.2, FR6.3)
    feedback_record = FeedbackRecord(
        session_id=session_id,
        rating=rating,
        comment_text=comment
    )
    db.session.add(feedback_record)
    db.session.commit()
    
    return jsonify({"status":"ok","message":"Feedback recorded. Thank you!"})


@app.get("/attractions")
def attractions():
    profiles = json.loads(Path("models/attraction_profiles.json").read_text())
    return jsonify({"count":len(profiles),"attractions":list(profiles.values())})


@app.get("/metadata")
def metadata():
    meta = json.loads(Path("models/model_metadata.json").read_text())
    return jsonify(meta)


@app.get("/admin/sessions")
@jwt_required()
def get_sessions():
    current_user = get_jwt_identity()
    user = AdminUser.query.get(current_user)
    if not user:
        return jsonify({"error": "Unauthorized"}), 401
    
    sessions = UserSession.query.order_by(UserSession.created_at.desc()).limit(100).all()
    return jsonify({"sessions": [
        {
            "session_id": s.session_id,
            "user_type": s.user_type,
            "session_start": s.session_start.isoformat() if s.session_start else None,
            "ip_address": s.ip_address,
            "device_type": s.device_type
        } for s in sessions
    ]})


@app.get("/admin/analytics")
@jwt_required()
def get_analytics():
    """Analytics dashboard (FR6.3)"""
    current_user = get_jwt_identity()
    user = AdminUser.query.get(current_user)
    if not user:
        return jsonify({"error": "Unauthorized"}), 401
    
    total_sessions = UserSession.query.count()
    total_feedback = FeedbackRecord.query.count()
    avg_rating = db.session.query(db.func.avg(FeedbackRecord.rating)).scalar() or 0
    
    # Top destinations from recommendations
    try:
        profiles = json.loads(Path("models/attraction_profiles.json").read_text())
        total_attractions = len(profiles)
    except:
        total_attractions = 0
    
    # Sessions by user type
    user_type_breakdown = db.session.query(
        UserSession.user_type, 
        db.func.count(UserSession.session_id)
    ).group_by(UserSession.user_type).all()
    
    return jsonify({
        "total_sessions": total_sessions,
        "total_feedback": total_feedback,
        "average_rating": round(float(avg_rating), 2),
        "total_attractions": total_attractions,
        "user_type_breakdown": {ut: count for ut, count in user_type_breakdown},
        "recent_feedback": [{
            "session_id": f.session_id,
            "rating": f.rating,
            "comment": f.comment_text,
            "submitted": f.submitted_at.isoformat()
        } for f in FeedbackRecord.query.order_by(FeedbackRecord.submitted_at.desc()).limit(10).all()]
    })


@app.put("/admin/attractions/<attraction_id>")
@jwt_required()
def update_attraction(attraction_id):
    """Update attraction profile (FR4.4)"""
    current_user = get_jwt_identity()
    user = AdminUser.query.get(current_user)
    if not user:
        return jsonify({"error": "Unauthorized"}), 401
    
    data = request.get_json(force=True, silent=True) or {}
    
    try:
        profiles = json.loads(Path("models/attraction_profiles.json").read_text())
        
        if attraction_id not in profiles:
            return jsonify({"error": "Attraction not found"}), 404
        
        # Store old value for audit
        old_value = json.dumps(profiles[attraction_id])
        
        # Update fields
        profiles[attraction_id].update({
            "name": data.get("name", profiles[attraction_id].get("name")),
            "description": data.get("description", profiles[attraction_id].get("description")),
            "category": data.get("category", profiles[attraction_id].get("category")),
            "province": data.get("province", profiles[attraction_id].get("province")),
            "cost_low_usd": float(data.get("cost_low_usd", profiles[attraction_id].get("cost_low_usd"))),
            "cost_high_usd": float(data.get("cost_high_usd", profiles[attraction_id].get("cost_high_usd"))),
        })
        
        # Write back
        Path("models/attraction_profiles.json").write_text(json.dumps(profiles, indent=2))
        
        # Log audit
        audit = AuditLog(
            actor_id=user.admin_id,
            action="update_attraction",
            entity_type="attraction",
            entity_id=attraction_id,
            old_value=old_value,
            new_value=json.dumps(profiles[attraction_id]),
            ip_address=request.remote_addr
        )
        db.session.add(audit)
        db.session.commit()
        
        return jsonify({"message": "Attraction updated", "attraction": profiles[attraction_id]})
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.delete("/admin/attractions/<attraction_id>")
@jwt_required()
def delete_attraction(attraction_id):
    """Delete attraction (FR4.4)"""
    current_user = get_jwt_identity()
    user = AdminUser.query.get(current_user)
    if not user:
        return jsonify({"error": "Unauthorized"}), 401
    
    try:
        profiles = json.loads(Path("models/attraction_profiles.json").read_text())
        
        if attraction_id not in profiles:
            return jsonify({"error": "Attraction not found"}), 404
        
        # Remove and save
        deleted = profiles.pop(attraction_id)
        Path("models/attraction_profiles.json").write_text(json.dumps(profiles, indent=2))
        
        # Log audit
        audit = AuditLog(
            actor_id=user.admin_id,
            action="delete_attraction",
            entity_type="attraction",
            entity_id=attraction_id,
            old_value=json.dumps(deleted),
            ip_address=request.remote_addr
        )
        db.session.add(audit)
        db.session.commit()
        
        return jsonify({"message": "Attraction deleted", "attraction_id": attraction_id})
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.post("/admin/model/retrain")
@jwt_required()
def retrain_model():
    """Trigger model retraining (FR3.8)"""
    current_user = get_jwt_identity()
    user = AdminUser.query.get(current_user)
    if not user:
        return jsonify({"error": "Unauthorized"}), 401
    
    try:
        # Log the retrain action
        audit = AuditLog(
            actor_id=user.admin_id,
            action="retrain_model",
            entity_type="model",
            ip_address=request.remote_addr
        )
        db.session.add(audit)
        db.session.commit()
        
        # Import and run training
        from train_model import train_all_models
        result = train_all_models()
        
        return jsonify({
            "message": "Model retraining initiated",
            "status": "success",
            "result": result
        })
    except Exception as e:
        log.error(f"Retraining error: {e}")
        return jsonify({"error": str(e)}), 500


@app.post("/admin/attractions")
@jwt_required()
def create_attraction():
    """Create new attraction (FR4.4)"""
    current_user = get_jwt_identity()
    user = AdminUser.query.get(current_user)
    if not user:
        return jsonify({"error": "Unauthorized"}), 401
    
    data = request.get_json(force=True, silent=True) or {}
    
    try:
        profiles = json.loads(Path("models/attraction_profiles.json").read_text())
        
        # Generate new ID
        attraction_id = f"attr_{uuid.uuid4().hex[:12]}"
        
        profiles[attraction_id] = {
            "attraction_id": attraction_id,
            "name": data.get("name"),
            "description": data.get("description"),
            "category": data.get("category"),
            "province": data.get("province"),
            "cost_low_usd": float(data.get("cost_low_usd", 0)),
            "cost_high_usd": float(data.get("cost_high_usd", 0)),
            "activities": data.get("activities", []),
            "interest_tags": data.get("interest_tags", []),
            "location_desc": data.get("location_desc", ""),
            "district": data.get("district", ""),
            "min_duration_hrs": int(data.get("min_duration_hrs", 1)),
            "max_duration_hrs": int(data.get("max_duration_hrs", 24))
        }
        
        Path("models/attraction_profiles.json").write_text(json.dumps(profiles, indent=2))
        
        # Log audit
        audit = AuditLog(
            actor_id=user.admin_id,
            action="create_attraction",
            entity_type="attraction",
            entity_id=attraction_id,
            new_value=json.dumps(profiles[attraction_id]),
            ip_address=request.remote_addr
        )
        db.session.add(audit)
        db.session.commit()
        
        return jsonify({"message": "Attraction created", "attraction_id": attraction_id})
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.get("/admin/dataset/versions")
@jwt_required()
def get_versions():
    """Get dataset versions (FR4.3)"""
    current_user = get_jwt_identity()
    user = AdminUser.query.get(current_user)
    if not user:
        return jsonify({"error": "Unauthorized"}), 401
    
    versions = DatasetVersion.query.order_by(DatasetVersion.uploaded_at.desc()).all()
    
    return jsonify({
        "versions": [{
            "version_id": v.version_id,
            "version_name": v.version_name,
            "uploaded_at": v.uploaded_at.isoformat(),
            "record_count": v.record_count,
            "is_active": v.is_active,
            "validation_status": v.validation_status
        } for v in versions]
    })


@app.post("/admin/dataset/upload")
@jwt_required()
def upload_dataset():
    """Upload new dataset version (FR4.4, FR4.5)"""
    current_user = get_jwt_identity()
    user = AdminUser.query.get(current_user)
    if not user:
        return jsonify({"error": "Unauthorized"}), 401
    
    try:
        if 'file' not in request.files:
            return jsonify({"error": "No file provided"}), 400
        
        file = request.files['file']
        if not file.filename.endswith('.json'):
            return jsonify({"error": "File must be JSON format"}), 400
        
        # Read and validate
        content = json.loads(file.read().decode('utf-8'))
        
        if not isinstance(content, dict):
            return jsonify({"error": "Invalid dataset format"}), 400
        
        # Save file
        version_name = f"dataset_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}"
        file_path = f"models/datasets/{version_name}.json"
        Path("models/datasets").mkdir(exist_ok=True)
        Path(file_path).write_text(json.dumps(content, indent=2))
        
        # Create version record
        version = DatasetVersion(
            version_name=version_name,
            file_path=file_path,
            record_count=len(content),
            uploaded_by=user.admin_id,
            validation_status="valid"
        )
        db.session.add(version)
        
        # Log audit
        audit = AuditLog(
            actor_id=user.admin_id,
            action="upload_dataset",
            entity_type="dataset",
            entity_id=version.version_id,
            ip_address=request.remote_addr
        )
        db.session.add(audit)
        db.session.commit()
        
        return jsonify({
            "message": "Dataset version uploaded",
            "version_id": version.version_id,
            "record_count": len(content)
        })
    except json.JSONDecodeError:
        return jsonify({"error": "Invalid JSON file"}), 400
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.post("/admin/dataset/activate/<version_id>")
@jwt_required()
def activate_version(version_id):
    """Activate dataset version (FR4.4)"""
    current_user = get_jwt_identity()
    user = AdminUser.query.get(current_user)
    if not user:
        return jsonify({"error": "Unauthorized"}), 401
    
    try:
        # Deactivate all versions
        DatasetVersion.query.update({DatasetVersion.is_active: False})
        
        # Activate selected
        version = DatasetVersion.query.get(version_id)
        if not version:
            return jsonify({"error": "Version not found"}), 404
        
        version.is_active = True
        
        # Log
        audit = AuditLog(
            actor_id=user.admin_id,
            action="activate_dataset",
            entity_type="dataset",
            entity_id=version_id,
            ip_address=request.remote_addr
        )
        db.session.add(audit)
        db.session.commit()
        
        return jsonify({"message": "Version activated"})
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.get("/admin/audit")
@jwt_required()
def get_audit_log():
    """Get audit log (FR6.3)"""
    current_user = get_jwt_identity()
    user = AdminUser.query.get(current_user)
    if not user:
        return jsonify({"error": "Unauthorized"}), 401
    
    limit = request.args.get('limit', 100, type=int)
    logs = AuditLog.query.order_by(AuditLog.timestamp.desc()).limit(limit).all()
    
    return jsonify({
        "audit_logs": [{
            "log_id": l.log_id,
            "action": l.action,
            "entity_type": l.entity_type,
            "entity_id": l.entity_id,
            "timestamp": l.timestamp.isoformat(),
            "actor_id": l.actor_id,
            "ip_address": l.ip_address
        } for l in logs]
    })


@app.get("/admin/analytics/export")
@jwt_required()
def export_analytics():
    """Export analytics report as CSV (FR6.3)"""
    current_user = get_jwt_identity()
    user = AdminUser.query.get(current_user)
    if not user:
        return jsonify({"error": "Unauthorized"}), 401
    
    try:
        import csv
        from io import StringIO
        
        # Build CSV
        output = StringIO()
        writer = csv.writer(output)
        
        # Summary
        writer.writerow(["AITS Analytics Report", datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S")])
        writer.writerow([])
        writer.writerow(["Summary Statistics"])
        writer.writerow(["Metric", "Value"])
        writer.writerow(["Total Sessions", UserSession.query.count()])
        writer.writerow(["Total Feedback", FeedbackRecord.query.count()])
        
        avg_rating = db.session.query(db.func.avg(FeedbackRecord.rating)).scalar()
        writer.writerow(["Average Rating", round(float(avg_rating or 0), 2)])
        
        writer.writerow([])
        writer.writerow(["Recent Feedback"])
        writer.writerow(["Session ID", "Rating", "Comment", "Submitted"])
        for f in FeedbackRecord.query.order_by(FeedbackRecord.submitted_at.desc()).limit(50).all():
            writer.writerow([f.session_id, f.rating, f.comment_text or "", f.submitted_at.isoformat()])
        
        writer.writerow([])
        writer.writerow(["Audit Log"])
        writer.writerow(["Action", "Entity", "Timestamp", "Actor"])
        for l in AuditLog.query.order_by(AuditLog.timestamp.desc()).limit(100).all():
            writer.writerow([l.action, l.entity_type or "", l.timestamp.isoformat(), l.actor_id[:8]])
        
        # Return CSV
        csv_data = output.getvalue()
        return app.response_class(
            response=csv_data,
            status=200,
            mimetype="text/csv",
            headers={"Content-Disposition": f"attachment;filename=aits-report-{datetime.utcnow().strftime('%Y%m%d')}.csv"}
        )
    except Exception as e:
        log.error(f"Export error: {e}")
        return jsonify({"error": str(e)}), 500


if __name__ == "__main__":
    port = int(os.getenv('PORT', '5001'))
    debug = os.getenv('NODE_ENV', '').lower() == 'development'
    app.run(host="0.0.0.0", port=port, debug=debug)
