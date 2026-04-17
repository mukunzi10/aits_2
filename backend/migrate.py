import os
from dotenv import load_dotenv
load_dotenv('.env')
import pymysql

conn = pymysql.connect(
    host=os.getenv('DB_HOST', 'localhost'),
    port=int(os.getenv('DB_PORT', 3306)),
    user=os.getenv('DB_USER', 'root'),
    password=os.getenv('DB_PASSWORD', ''),
    database='aits'
)
cur = conn.cursor()

migrations = [
    # feedback_records
    "ALTER TABLE feedback_records ADD COLUMN IF NOT EXISTS comment_text TEXT NULL",
    "ALTER TABLE feedback_records ADD COLUMN IF NOT EXISTS submitted_at DATETIME NULL DEFAULT CURRENT_TIMESTAMP",
    # recommendation_history
    "ALTER TABLE recommendation_history ADD COLUMN IF NOT EXISTS query_text TEXT NULL",
    "ALTER TABLE recommendation_history ADD COLUMN IF NOT EXISTS interests VARCHAR(200) NULL",
    "ALTER TABLE recommendation_history ADD COLUMN IF NOT EXISTS budget_max FLOAT NULL",
    "ALTER TABLE recommendation_history ADD COLUMN IF NOT EXISTS top_result VARCHAR(200) NULL",
    "ALTER TABLE recommendation_history ADD COLUMN IF NOT EXISTS result_count INT NULL",
    "ALTER TABLE recommendation_history ADD COLUMN IF NOT EXISTS created_at DATETIME NULL DEFAULT CURRENT_TIMESTAMP",
    # dataset_versions
    "ALTER TABLE dataset_versions ADD COLUMN IF NOT EXISTS record_count INT NULL DEFAULT 0",
    "ALTER TABLE dataset_versions ADD COLUMN IF NOT EXISTS uploaded_by VARCHAR(255) NULL",
    "ALTER TABLE dataset_versions ADD COLUMN IF NOT EXISTS uploaded_at DATETIME NULL DEFAULT CURRENT_TIMESTAMP",
    "ALTER TABLE dataset_versions ADD COLUMN IF NOT EXISTS validation_status VARCHAR(50) NULL DEFAULT 'pending'",
    "ALTER TABLE dataset_versions ADD COLUMN IF NOT EXISTS is_active TINYINT(1) NOT NULL DEFAULT 0",
    # admin_users — ensure reset token cols exist
    "ALTER TABLE admin_users ADD COLUMN IF NOT EXISTS reset_token VARCHAR(64) NULL",
    "ALTER TABLE admin_users ADD COLUMN IF NOT EXISTS reset_token_expires DATETIME NULL",
]

for sql in migrations:
    cur.execute(sql)
    col = sql.split('EXISTS ')[1].split(' ')[0]
    print(f"OK: {col}")

conn.commit()
conn.close()
print("\nAll migrations applied successfully.")
