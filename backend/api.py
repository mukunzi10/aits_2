"""
AITS — Flask REST API
SRSD §6.2, FR3.3, FR3.4, FR5.1, FR6.1, FR6.2
"""

import logging, json, uuid, os
from datetime import datetime, timedelta
from dotenv import load_dotenv
load_dotenv(dotenv_path=os.path.join(os.path.dirname(__file__), '.env'))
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

# Always return JSON for JWT errors — prevents "<!doctype" parse errors in frontend
@jwt.expired_token_loader
def expired_token_callback(jwt_header, jwt_payload):
    return jsonify({"error": "Token has expired. Please log in again."}), 401

@jwt.invalid_token_loader
def invalid_token_callback(reason):
    return jsonify({"error": "Invalid token: " + reason}), 401

@jwt.unauthorized_loader
def missing_token_callback(reason):
    return jsonify({"error": "Authorization required: " + reason}), 401

@jwt.revoked_token_loader
def revoked_token_callback(jwt_header, jwt_payload):
    return jsonify({"error": "Token has been revoked."}), 401

engine = AITSRecommender().load()

FEEDBACK_LOG = Path("data/feedback_log.jsonl")
FEEDBACK_LOG.parent.mkdir(exist_ok=True)

# ── RBAC helpers (FR-U2) ──────────────────────────────────────────────────
def require_admin():
    """Returns admin user or None. Use in jwt_required routes."""
    identity = get_jwt_identity()
    # Reject tourist tokens on admin endpoints
    if isinstance(identity, str) and identity.startswith('tourist:'):
        return None
    return AdminUser.query.filter_by(admin_id=identity).first()

# Database Models — aligned to existing MySQL schema (no cross-table FKs to avoid errno 150)
_INNODB = {'mysql_engine': 'InnoDB', 'mysql_charset': 'utf8mb4', 'extend_existing': True}

class AdminUser(db.Model):
    __tablename__ = 'admin_users'
    __table_args__ = _INNODB
    admin_id      = db.Column(db.String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    full_name     = db.Column(db.String(150), nullable=False)
    email         = db.Column(db.String(255), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    role          = db.Column(db.String(50), default='admin')
    is_active     = db.Column(db.Boolean, default=True)
    last_login    = db.Column(db.DateTime)
    created_at    = db.Column(db.DateTime, default=datetime.utcnow)
    # FR1.7 — account lockout (column is failed_logins in existing DB)
    failed_attempts = db.Column('failed_logins', db.Integer, default=0)
    locked_until  = db.Column(db.DateTime, nullable=True)
    # FR1.5 — password reset (handled via reset_tokens table)
    reset_token         = db.Column(db.String(64), nullable=True)
    reset_token_expires = db.Column(db.DateTime, nullable=True)
    # FR1.3 — MFA (TOTP)
    mfa_secret  = db.Column(db.String(255), nullable=True)
    mfa_enabled = db.Column(db.Boolean, default=False)

class UserSession(db.Model):
    __tablename__ = 'user_sessions'
    __table_args__ = _INNODB
    # session_id is VARCHAR(100) in existing DB
    session_id    = db.Column(db.String(100), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_type     = db.Column(db.String(30), default='tourist')
    session_start = db.Column(db.DateTime, default=datetime.utcnow)
    session_end   = db.Column(db.DateTime)
    ip_address    = db.Column(db.String(45))
    device_type   = db.Column(db.String(200))
    created_at    = db.Column(db.DateTime, default=datetime.utcnow)

class AuditLog(db.Model):
    __tablename__ = 'audit_logs'
    __table_args__ = _INNODB
    log_id      = db.Column(db.Integer, primary_key=True, autoincrement=True)
    actor_id    = db.Column(db.String(36))   # no FK — avoids errno 150 with existing schema
    action      = db.Column(db.String(100), nullable=False)
    entity_type = db.Column(db.String(50))
    entity_id   = db.Column(db.String(36))
    old_value   = db.Column(db.Text)
    new_value   = db.Column(db.Text)
    ip_address  = db.Column(db.String(45))
    timestamp   = db.Column(db.DateTime, default=datetime.utcnow)

class FeedbackRecord(db.Model):
    __tablename__ = 'feedback_records'
    __table_args__ = _INNODB
    feedback_id  = db.Column(db.Integer, primary_key=True, autoincrement=True)
    session_id   = db.Column(db.String(100))  # no FK — matches VARCHAR(100) in user_sessions
    rating       = db.Column(db.Integer, default=3)
    comment_text = db.Column(db.Text)
    submitted_at = db.Column(db.DateTime, default=datetime.utcnow)

class DatasetVersion(db.Model):
    __tablename__ = 'dataset_versions'
    __table_args__ = _INNODB
    version_id        = db.Column(db.String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    version_name      = db.Column(db.String(100), nullable=False)
    file_path         = db.Column(db.String(500), nullable=False)
    record_count      = db.Column(db.Integer, default=0)
    uploaded_by       = db.Column(db.String(255))  # no FK — avoids collation mismatch
    uploaded_at       = db.Column(db.DateTime, default=datetime.utcnow)
    is_active         = db.Column(db.Boolean, default=False)
    validation_status = db.Column(db.String(50), default='pending')

class TouristUser(db.Model):
    __tablename__ = 'tourist_users'
    __table_args__ = _INNODB
    user_id       = db.Column(db.String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    full_name     = db.Column(db.String(150), nullable=False)
    email         = db.Column(db.String(255), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    nationality   = db.Column(db.String(100), default='Other')
    visitor_type  = db.Column(db.String(30), default='international')
    is_active     = db.Column(db.Boolean, default=True)
    last_login    = db.Column(db.DateTime)
    created_at    = db.Column(db.DateTime, default=datetime.utcnow)

# FR1.8 — Tourist recommendation history
class RecommendationHistory(db.Model):
    __tablename__ = 'recommendation_history'
    __table_args__ = _INNODB
    history_id   = db.Column(db.Integer, primary_key=True, autoincrement=True)
    user_id      = db.Column(db.String(36), nullable=True)  # no FK — avoids collation issues
    session_id   = db.Column(db.String(36))
    query_text   = db.Column(db.Text)
    interests    = db.Column(db.String(200))
    budget_max   = db.Column(db.Float)
    top_result   = db.Column(db.String(200))
    result_count = db.Column(db.Integer)
    created_at   = db.Column(db.DateTime, default=datetime.utcnow)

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


# ── Tourist auth endpoints ────────────────────────────────────────────────
@app.post("/user/register")
def user_register():
    data = request.get_json(force=True, silent=True) or {}
    full_name = data.get('full_name', '').strip()
    email     = data.get('email', '').strip().lower()
    password  = data.get('password', '')
    nationality = data.get('nationality', 'Other')

    if not full_name or not email or not password:
        return jsonify({"error": "Name, email and password are required"}), 400
    if len(password) < 6:
        return jsonify({"error": "Password must be at least 6 characters"}), 400
    if TouristUser.query.filter_by(email=email).first():
        return jsonify({"error": "Email already registered"}), 409

    hashed = bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')
    user = TouristUser(full_name=full_name, email=email, password_hash=hashed,
                       nationality=data.get('nationality', 'Other'),
                       visitor_type=data.get('visitor_type', 'international'))
    db.session.add(user)
    db.session.commit()

    token = create_access_token(identity=f"tourist:{user.user_id}")
    return jsonify({
        "access_token": token,
        "user": {"user_id": user.user_id, "full_name": user.full_name, "email": user.email, "role": "tourist", "visitor_type": user.visitor_type or "international"}
    }), 201


@app.post("/user/login")
def user_login():
    data = request.get_json(force=True, silent=True) or {}
    email    = data.get('email', '').strip().lower()
    password = data.get('password', '')

    if not email or not password:
        return jsonify({"error": "Email and password required"}), 400

    user = TouristUser.query.filter_by(email=email, is_active=True).first()
    if not user or not bcrypt.checkpw(password.encode('utf-8'), user.password_hash.encode('utf-8')):
        return jsonify({"error": "Invalid email or password"}), 401

    user.last_login = datetime.utcnow()
    db.session.commit()

    token = create_access_token(identity=f"tourist:{user.user_id}")
    return jsonify({
        "access_token": token,
        "user": {
            "user_id": user.user_id,
            "full_name": user.full_name,
            "email": user.email,
            "role": "tourist",
            "visitor_type": user.visitor_type or "international",
            "nationality": user.nationality or "Other"
        }
    })


# ── Serve frontend ────────────────────────────────────────────────────────
@app.get("/")
def serve_index():
    resp = send_from_directory(str(FRONTEND_DIR), "index.html")
    resp.headers["Content-Type"] = "text/html; charset=utf-8"
    return resp

@app.get("/admin")
def serve_admin():
    resp = send_from_directory(str(FRONTEND_DIR), "admin.html")
    resp.headers["Content-Type"] = "text/html; charset=utf-8"
    return resp

@app.get("/admin-login")
def serve_admin_login():
    resp = send_from_directory(str(FRONTEND_DIR), "admin-login.html")
    resp.headers["Content-Type"] = "text/html; charset=utf-8"
    return resp

@app.get("/user-login")
def serve_user_login():
    resp = send_from_directory(str(FRONTEND_DIR), "user-login.html")
    resp.headers["Content-Type"] = "text/html; charset=utf-8"
    return resp

@app.get("/register")
def serve_register():
    resp = send_from_directory(str(FRONTEND_DIR), "tourist-register.html")
    resp.headers["Content-Type"] = "text/html; charset=utf-8"
    return resp

@app.get("/mfa-setup")
def serve_mfa_setup():
    resp = send_from_directory(str(FRONTEND_DIR), "mfa-setup.html")
    resp.headers["Content-Type"] = "text/html; charset=utf-8"
    return resp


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

    user = AdminUser.query.filter_by(email=email).first()

    # FR1.7 — check lockout
    if user and user.locked_until and user.locked_until > datetime.utcnow():
        remaining = int((user.locked_until - datetime.utcnow()).total_seconds() / 60)
        log.warning(f"Locked account login attempt: {email} from {request.remote_addr}")
        return jsonify({"error": f"Account locked. Try again in {remaining} minute(s)."}), 423

    if not user or not user.is_active or not bcrypt.checkpw(password.encode('utf-8'), user.password_hash.encode('utf-8')):
        # FR1.6 — log failed attempt
        log.warning(f"Failed login attempt for {email} from {request.remote_addr}")
        if user:
            user.failed_attempts = (user.failed_attempts or 0) + 1
            # FR1.7 — lock after 5 failures
            if user.failed_attempts >= 5:
                user.locked_until = datetime.utcnow() + timedelta(minutes=1)
                db.session.commit()
                return jsonify({"error": "Account locked after 5 failed attempts. Try again in 1 minute."}), 423
            db.session.commit()
        return jsonify({"error": "Invalid credentials"}), 401

    # Successful login — reset counters
    user.failed_attempts = 0
    user.locked_until = None
    user.last_login = datetime.utcnow()
    db.session.commit()

    access_token = create_access_token(identity=user.admin_id, expires_delta=None)

    audit = AuditLog(actor_id=user.admin_id, action="login", ip_address=request.remote_addr)
    db.session.add(audit)
    db.session.commit()

    # FR1.3 — ENFORCE MFA for all admins (auto-generate secret if not set)
    import pyotp
    if not user.mfa_secret:
        user.mfa_secret = pyotp.random_base32()
        db.session.commit()

    # Generate current TOTP code and send via email
    totp = pyotp.TOTP(user.mfa_secret)
    code = totp.now()
    email_sent = False
    if mail:
        try:
            msg = Message(
                subject="AITS Rwanda — Your Login Verification Code",
                recipients=[user.email],
                body=f"""Hello {user.full_name},

Your AITS Admin login verification code is:

    {code}

This code is valid for 30 seconds.

If you did not attempt to log in, please secure your account immediately.

— AITS Rwanda Travel AI System
"""
            )
            mail.send(msg)
            email_sent = True
            log.info(f"MFA code sent to {user.email}")
        except Exception as e:
            log.error(f"Failed to send MFA email: {e}")
    else:
        log.info(f"[DEV] MFA code for {user.email}: {code}")

    return jsonify({
        "mfa_required": True,
        "email": user.email,
        "mfa_setup_needed": not user.mfa_enabled,
        "email_sent": email_sent,
        "message": f"Verification code sent to {user.email}" if email_sent else f"[Dev] Code: {code}"
    })


# FR1.3 — MFA setup for first-time login (no auth required, uses email)
@app.get("/admin/mfa/setup-for/<email>")
def mfa_setup_for(email):
    import pyotp, qrcode, base64
    from io import BytesIO
    user = AdminUser.query.filter_by(email=email, is_active=True).first()
    if not user:
        return jsonify({"error": "User not found"}), 404
    if not user.mfa_secret:
        user.mfa_secret = pyotp.random_base32()
        db.session.commit()
    totp = pyotp.TOTP(user.mfa_secret)
    uri  = totp.provisioning_uri(name=user.email, issuer_name="AITS Rwanda")
    img  = qrcode.make(uri)
    buf  = BytesIO()
    img.save(buf, format='PNG')
    qr_b64 = base64.b64encode(buf.getvalue()).decode()
    return jsonify({"secret": user.mfa_secret, "qr_code": f"data:image/png;base64,{qr_b64}"})
@app.get("/admin/mfa/status")
@jwt_required()
def mfa_status():
    user = require_admin()
    if not user:
        return jsonify({"error": "Unauthorized"}), 401
    return jsonify({"mfa_enabled": bool(user.mfa_enabled)})


# FR1.3 — MFA setup: generate secret and QR code
@app.post("/admin/mfa/setup")
@jwt_required()
def mfa_setup():
    import pyotp, qrcode, base64
    from io import BytesIO
    user = require_admin()
    if not user:
        return jsonify({"error": "Unauthorized"}), 401
    secret = pyotp.random_base32()
    user.mfa_secret = secret
    db.session.commit()
    totp = pyotp.TOTP(secret)
    uri  = totp.provisioning_uri(name=user.email, issuer_name="AITS Rwanda")
    img  = qrcode.make(uri)
    buf  = BytesIO()
    img.save(buf, format='PNG')
    qr_b64 = base64.b64encode(buf.getvalue()).decode()
    return jsonify({"secret": secret, "qr_code": f"data:image/png;base64,{qr_b64}", "uri": uri})


# FR1.3 — MFA verify and enable
@app.post("/admin/mfa/verify")
@jwt_required()
def mfa_verify():
    import pyotp
    user = require_admin()
    if not user or not user.mfa_secret:
        return jsonify({"error": "MFA not set up"}), 400
    data = request.get_json(force=True, silent=True) or {}
    code = data.get('code', '')
    totp = pyotp.TOTP(user.mfa_secret)
    if not totp.verify(code, valid_window=1):
        return jsonify({"error": "Invalid MFA code"}), 401
    user.mfa_enabled = True
    db.session.commit()
    return jsonify({"message": "MFA enabled successfully"})


# FR1.3 — MFA check during login (called after password auth)
@app.post("/admin/mfa/check")
def mfa_check():
    import pyotp
    data  = request.get_json(force=True, silent=True) or {}
    email = data.get('email', '').strip().lower()
    code  = data.get('code', '')
    user  = AdminUser.query.filter_by(email=email, is_active=True).first()
    if not user or not user.mfa_secret:
        return jsonify({"error": "MFA not set up for this account"}), 400
    totp = pyotp.TOTP(user.mfa_secret)
    if not totp.verify(code, valid_window=1):
        return jsonify({"error": "Invalid MFA code. Please try again."}), 401
    # Auto-enable MFA on first successful verification
    if not user.mfa_enabled:
        user.mfa_enabled = True
        db.session.commit()
    access_token = create_access_token(identity=user.admin_id, expires_delta=None)
    audit = AuditLog(actor_id=user.admin_id, action="mfa_login", ip_address=request.remote_addr)
    db.session.add(audit)
    db.session.commit()
    return jsonify({
        "access_token": access_token,
        "user": {"admin_id": user.admin_id, "full_name": user.full_name, "email": user.email, "role": user.role}
    })


# FR1.3 — MFA disable
@app.post("/admin/mfa/disable")
@jwt_required()
def mfa_disable():
    user = require_admin()
    if not user:
        return jsonify({"error": "Unauthorized"}), 401
    user.mfa_enabled = False
    user.mfa_secret  = None
    db.session.commit()
    return jsonify({"message": "MFA disabled"})

@app.post("/admin/create")
def create_admin():
    """Create initial admin — only works when no admin exists yet."""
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


# FR1.5 — Password reset request
@app.post("/admin/password-reset/request")
def admin_password_reset_request():
    data  = request.get_json(force=True, silent=True) or {}
    email = data.get('email', '').strip().lower()
    user  = AdminUser.query.filter_by(email=email, is_active=True).first()
    # Always return 200 to prevent email enumeration
    if user:
        import secrets
        token = secrets.token_urlsafe(32)
        user.reset_token = token
        user.reset_token_expires = datetime.utcnow() + timedelta(hours=1)
        db.session.commit()
        reset_url = f"http://localhost:5000/admin-login?reset_token={token}"
        if mail:
            try:
                msg = Message("AITS Password Reset", recipients=[email])
                msg.body = f"Click to reset your password (valid 1 hour):\n{reset_url}"
                mail.send(msg)
            except Exception as e:
                log.error(f"Email send failed: {e}")
        else:
            log.info(f"[DEV] Password reset token for {email}: {token}")
    return jsonify({"message": "If that email exists, a reset link has been sent."})


# FR1.5 — Password reset confirm
@app.post("/admin/password-reset/confirm")
def admin_password_reset_confirm():
    data     = request.get_json(force=True, silent=True) or {}
    token    = data.get('token', '')
    password = data.get('password', '')
    if len(password) < 8:
        return jsonify({"error": "Password must be at least 8 characters"}), 400
    user = AdminUser.query.filter_by(reset_token=token).first()
    if not user or not user.reset_token_expires or user.reset_token_expires < datetime.utcnow():
        return jsonify({"error": "Invalid or expired reset token"}), 400
    user.password_hash    = bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')
    user.reset_token      = None
    user.reset_token_expires = None
    user.failed_attempts  = 0
    user.locked_until     = None
    db.session.commit()
    return jsonify({"message": "Password reset successful. You can now log in."})


# FR1.7 — Admin unlock endpoint (for manual unlock by another admin)
@app.post("/admin/unlock/<target_email>")
@jwt_required()
def admin_unlock(target_email):
    user = require_admin()
    if not user:
        return jsonify({"error": "Unauthorized"}), 401
    target = AdminUser.query.filter_by(email=target_email).first()
    if not target:
        return jsonify({"error": "User not found"}), 404
    target.failed_attempts = 0
    target.locked_until    = None
    audit = AuditLog(actor_id=user.admin_id, action="unlock_account",
                     entity_type="admin_user", entity_id=target.admin_id,
                     ip_address=request.remote_addr)
    db.session.add(audit)
    db.session.commit()
    return jsonify({"message": f"Account {target_email} unlocked"})


@app.get("/user/history")
@jwt_required()
def user_history():
    """FR1.8 — Get tourist recommendation history."""
    identity = get_jwt_identity()
    if not identity.startswith('tourist:'):
        return jsonify({"error": "Unauthorized"}), 401
    user_id = identity[8:]
    history = RecommendationHistory.query.filter_by(user_id=user_id)\
        .order_by(RecommendationHistory.created_at.desc()).limit(20).all()
    return jsonify({"history": [{
        "history_id": h.history_id,
        "query_text": h.query_text,
        "interests":  h.interests,
        "budget_max": h.budget_max,
        "top_result": h.top_result,
        "result_count": h.result_count,
        "created_at": h.created_at.isoformat()
    } for h in history]})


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
        party_size    = int(data.get("party_size", 1)),
    )
    top_n   = max(3, min(10, int(data.get("top_n",5))))
    results = engine.recommend(pref, top_n=top_n)
    session_id = str(uuid.uuid4())[:8]

    # FR3.9 — log recommendation query
    log.info(f"[RECOMMEND] session={session_id} interests={pref.interests} "
             f"budget={pref.budget_min}-{pref.budget_max} days={pref.duration_days} "
             f"party={pref.party_size} top1={results[0].name if results else 'none'} "
             f"score={results[0].suitability_score if results else 0}")

    # FR1.8 — save recommendation history for logged-in tourists
    auth_header = request.headers.get('Authorization', '')
    if auth_header.startswith('Bearer ') and results:
        try:
            from flask_jwt_extended import decode_token
            token_data = decode_token(auth_header[7:])
            identity = token_data.get('sub', '')
            if identity.startswith('tourist:'):
                user_id = identity[8:]
                hist = RecommendationHistory(
                    user_id=user_id, session_id=session_id,
                    query_text=data.get('text', '')[:500],
                    interests=','.join(pref.interests),
                    budget_max=pref.budget_max,
                    top_result=results[0].name if results else '',
                    result_count=len(results)
                )
                db.session.add(hist)
                db.session.commit()
        except Exception:
            pass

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
    user = require_admin()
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
    user = require_admin()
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


@app.get("/admin/attractions/<attraction_id>")
@jwt_required()
def get_attraction(attraction_id):
    """Get single attraction by ID for editing (FR4.4)"""
    user = require_admin()
    if not user:
        return jsonify({"error": "Unauthorized"}), 401
    try:
        profiles = json.loads(Path("models/attraction_profiles.json").read_text())
        if attraction_id not in profiles:
            return jsonify({"error": "Attraction not found"}), 404
        return jsonify({"attraction": profiles[attraction_id], "key": attraction_id})
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.put("/admin/attractions/<attraction_id>")
@jwt_required()
def update_attraction(attraction_id):
    """Update attraction profile (FR4.4)"""
    user = require_admin()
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
    user = require_admin()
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


@app.get("/admin/dataset/export")
@jwt_required()
def export_dataset():
    """FR4.6 — Export current active dataset as CSV."""
    user = require_admin()
    if not user:
        return jsonify({"error": "Unauthorized"}), 401
    try:
        import csv
        from io import StringIO
        profiles = json.loads(Path("models/attraction_profiles.json").read_text())
        output = StringIO()
        writer = csv.writer(output)
        writer.writerow(["attraction_id","name","category","province","district",
                         "location_desc","description","activities","interest_tags",
                         "cost_low_usd","cost_high_usd","min_duration_hrs","max_duration_hrs"])
        for name, p in profiles.items():
            writer.writerow([p.get("attraction_id",""), name, p.get("category",""),
                             p.get("province",""), p.get("district",""),
                             p.get("location_desc",""), p.get("description",""),
                             p.get("activities",""), p.get("interest_tags",""),
                             p.get("cost_low_usd",""), p.get("cost_high_usd",""),
                             p.get("min_duration_hrs",""), p.get("max_duration_hrs","")])
        audit = AuditLog(actor_id=user.admin_id, action="export_dataset",
                         entity_type="dataset", ip_address=request.remote_addr)
        db.session.add(audit); db.session.commit()
        return app.response_class(
            response=output.getvalue(), status=200, mimetype="text/csv",
            headers={"Content-Disposition": f"attachment;filename=aits-dataset-{datetime.utcnow().strftime('%Y%m%d')}.csv"}
        )
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.get("/admin/dataset/changelog")
@jwt_required()
def dataset_changelog():
    """FR4.7 — Dataset change log."""
    user = require_admin()
    if not user:
        return jsonify({"error": "Unauthorized"}), 401
    logs = AuditLog.query.filter(
        AuditLog.entity_type == "dataset"
    ).order_by(AuditLog.timestamp.desc()).limit(50).all()
    return jsonify({"changelog": [{
        "action": l.action, "timestamp": l.timestamp.isoformat(),
        "actor_id": l.actor_id, "details": l.new_value or l.old_value or ""
    } for l in logs]})


@app.get("/admin/performance")
@jwt_required()
def performance_metrics():
    """NFR-P — System performance metrics."""
    user = require_admin()
    if not user:
        return jsonify({"error": "Unauthorized"}), 401
    import time
    # Measure recommendation latency
    from recommender import TouristPreference
    t0 = time.time()
    engine.recommend(TouristPreference(budget_max=100, interests=["wildlife"]), top_n=5)
    rec_ms = round((time.time() - t0) * 1000, 1)
    # Model metrics
    try:
        meta = json.loads(Path("models/model_metadata.json").read_text())
        r2   = meta.get("rf_r2", 0)
        mae  = meta.get("rf_mae", 0)
        nfr  = meta.get("nfr_p6_met", False)
    except Exception:
        r2 = mae = 0; nfr = False
    return jsonify({
        "recommendation_latency_ms": rec_ms,
        "nfr_p2_met": rec_ms <= 8000,
        "model_r2": r2,
        "model_mae": mae,
        "nfr_p6_met": nfr,
        "total_sessions": UserSession.query.count(),
        "total_feedback": FeedbackRecord.query.count(),
        "avg_rating": round(float(db.session.query(db.func.avg(FeedbackRecord.rating)).scalar() or 0), 2),
        "measured_at": datetime.utcnow().isoformat()
    })


@app.post("/admin/model/retrain")
@jwt_required()
def retrain_model():
    """FR3.8, FR6.4 — Trigger model retraining using accumulated feedback."""
    user = require_admin()
    if not user:
        return jsonify({"error": "Unauthorized"}), 401
    try:
        # FR6.4 — Check feedback count to inform retraining
        fb_count = FeedbackRecord.query.count()
        avg_rating = db.session.query(db.func.avg(FeedbackRecord.rating)).scalar() or 0

        audit = AuditLog(
            actor_id=user.admin_id, action="retrain_model",
            entity_type="model",
            new_value=json.dumps({"feedback_count": fb_count, "avg_rating": round(float(avg_rating), 2)}),
            ip_address=request.remote_addr
        )
        db.session.add(audit)
        db.session.commit()

        from train_model import train_all_models
        result = train_all_models()

        # Reload the engine with new model
        global engine
        from recommender import AITSRecommender
        engine = AITSRecommender().load()
        log.info("Engine reloaded with new model")

        return jsonify({
            "message": "Model retrained and reloaded successfully",
            "status": "success",
            "feedback_used": fb_count,
            "avg_feedback_rating": round(float(avg_rating), 2),
            "result": result
        })
    except Exception as e:
        log.error(f"Retraining error: {e}")
        return jsonify({"error": str(e)}), 500


@app.post("/admin/attractions")
@jwt_required()
def create_attraction():
    """Create new attraction (FR4.4)"""
    user = require_admin()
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
    user = require_admin()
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
    user = require_admin()
    if not user:
        return jsonify({"error": "Unauthorized"}), 401

    try:
        if 'file' not in request.files:
            return jsonify({"error": "No file provided"}), 400

        file = request.files['file']
        fname = file.filename.lower()

        # ── Parse based on file type ──────────────────────────────────────
        if fname.endswith('.json'):
            raw = file.read().decode('utf-8')
            content = json.loads(raw)
            if not isinstance(content, dict):
                return jsonify({"error": "JSON must be an object keyed by attraction name"}), 400

        elif fname.endswith('.xlsx') or fname.endswith('.xls'):
            import pandas as pd
            from io import BytesIO
            df = pd.read_excel(BytesIO(file.read()))
            if 'area of attraction' not in df.columns:
                return jsonify({"error": "XLSX must have an 'area of attraction' column"}), 400
            content = {}
            for _, row in df.iterrows():
                name = str(row.get('area of attraction', '')).strip()
                if not name:
                    continue
                content[name] = {
                    "attraction_id":   str(row.get('attraction_id', '')),
                    "category":        str(row.get('category', '')),
                    "province":        str(row.get('province', '')),
                    "district":        str(row.get('district', '')),
                    "location_desc":   str(row.get('location_desc', '')),
                    "description":     str(row.get('description', '')),
                    "activities":      str(row.get('activities', '')),
                    "interest_tags":   str(row.get('interest_tags', '')),
                    "cost_low_usd":    float(row.get('cost_low_usd', 0) or 0),
                    "cost_high_usd":   float(row.get('cost_high_usd', 0) or 0),
                    "min_duration_hrs": float(row.get('min_duration_hrs', 1) or 1),
                    "max_duration_hrs": float(row.get('max_duration_hrs', 8) or 8),
                }

        elif fname.endswith('.csv'):
            import pandas as pd
            from io import StringIO
            df = pd.read_csv(StringIO(file.read().decode('utf-8')))
            if 'area of attraction' not in df.columns:
                return jsonify({"error": "CSV must have an 'area of attraction' column"}), 400
            content = {}
            for _, row in df.iterrows():
                name = str(row.get('area of attraction', '')).strip()
                if not name:
                    continue
                content[name] = {
                    "attraction_id":   str(row.get('attraction_id', '')),
                    "category":        str(row.get('category', '')),
                    "province":        str(row.get('province', '')),
                    "district":        str(row.get('district', '')),
                    "location_desc":   str(row.get('location_desc', '')),
                    "description":     str(row.get('description', '')),
                    "activities":      str(row.get('activities', '')),
                    "interest_tags":   str(row.get('interest_tags', '')),
                    "cost_low_usd":    float(row.get('cost_low_usd', 0) or 0),
                    "cost_high_usd":   float(row.get('cost_high_usd', 0) or 0),
                    "min_duration_hrs": float(row.get('min_duration_hrs', 1) or 1),
                    "max_duration_hrs": float(row.get('max_duration_hrs', 8) or 8),
                }
        else:
            return jsonify({"error": "Unsupported file type. Use .json, .xlsx, or .csv"}), 400

        if not content:
            return jsonify({"error": "File is empty or has no valid rows"}), 400

        # FR4.5 — Validate structure and completeness
        REQUIRED_FIELDS = ["category","province","district","description","activities",
                           "interest_tags","cost_low_usd","cost_high_usd",
                           "min_duration_hrs","max_duration_hrs"]
        errors, seen_ids = [], set()
        for name, rec in content.items():
            missing = [f for f in REQUIRED_FIELDS if f not in rec]
            if missing:
                errors.append(f"'{name}' missing fields: {missing}")
            aid = rec.get("attraction_id","")
            if aid in seen_ids:
                errors.append(f"Duplicate attraction_id: {aid}")
            if aid:
                seen_ids.add(aid)
        if errors:
            return jsonify({"error": "Validation failed", "details": errors[:10]}), 400

        version_name = f"dataset_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}"
        file_path = f"models/datasets/{version_name}.json"
        Path("models/datasets").mkdir(exist_ok=True)
        Path(file_path).write_text(json.dumps(content, indent=2))

        version = DatasetVersion(
            version_name=version_name, file_path=file_path,
            record_count=len(content), uploaded_by=user.admin_id,
            validation_status="valid"
        )
        db.session.add(version)

        # FR4.7 — Dataset change log
        audit = AuditLog(
            actor_id=user.admin_id, action="upload_dataset",
            entity_type="dataset", entity_id=version.version_id,
            new_value=json.dumps({"version_name": version_name, "record_count": len(content)}),
            ip_address=request.remote_addr
        )
        db.session.add(audit)
        db.session.commit()

        return jsonify({
            "message": f"Dataset uploaded and validated ({fname.split('.')[-1].upper()} format)",
            "version_id": version.version_id,
            "record_count": len(content),
            "validation": "passed"
        })
    except json.JSONDecodeError:
        return jsonify({"error": "Invalid JSON file"}), 400
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.post("/admin/dataset/activate/<version_id>")
@jwt_required()
def activate_version(version_id):
    """Activate dataset version (FR4.4)"""
    user = require_admin()
    if not user:
        return jsonify({"error": "Unauthorized"}), 401
    
    try:
        # Deactivate all versions
        DatasetVersion.query.update({DatasetVersion.is_active: False})
        
        # Activate selected
        version = DatasetVersion.query.filter_by(version_id=version_id).first()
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
    user = require_admin()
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
    user = require_admin()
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
    port = int(os.getenv('PORT', '5000'))
    debug = os.getenv('NODE_ENV', '').lower() == 'development'
    app.run(host="0.0.0.0", port=port, debug=debug)
