"""
AITS — Model Evaluator & Auto-Retrain
SRSD FR3.8, FR4.4, FR6.4, NFR-P6
"""
import json, logging, subprocess
from pathlib import Path
from datetime import datetime

logging.basicConfig(level=logging.INFO, format="%(asctime)s  [%(levelname)s]  %(message)s")
log = logging.getLogger(__name__)

META          = Path("models/model_metadata.json")
FEEDBACK_LOG  = Path("data/feedback_log.jsonl")
R2_THRESHOLD  = 0.70
FEEDBACK_MIN  = 50


def evaluate():
    if not META.exists():
        raise FileNotFoundError("Run train_model.py first")
    meta = json.loads(META.read_text())
    fb_n = sum(1 for _ in FEEDBACK_LOG.open()) if FEEDBACK_LOG.exists() else 0
    needs = (not meta.get("nfr_p6_met") or meta.get("rf_r2",0) < R2_THRESHOLD or fb_n >= FEEDBACK_MIN)
    log.info(f"Model: {meta['model_id']} | R²={meta.get('rf_r2')} | MAE={meta.get('rf_mae')} | NFR-P6={meta.get('nfr_p6_met')}")
    log.info(f"Feedback samples: {fb_n} | Needs retrain: {needs}")
    return {"model_id":meta["model_id"],"r2":meta.get("rf_r2"),"mae":meta.get("rf_mae"),
            "nfr_p6_met":meta.get("nfr_p6_met"),"feedback_count":fb_n,"needs_retrain":needs,
            "evaluated_at":datetime.now().isoformat()}


def log_feedback(session_id: str, rating: int, comment: str = ""):
    import json as _json
    FEEDBACK_LOG.parent.mkdir(parents=True, exist_ok=True)
    with FEEDBACK_LOG.open("a") as f:
        f.write(_json.dumps({"session_id":session_id,"rating":rating,
                             "comment_text":comment,"submitted_at":datetime.now().isoformat()})+"\n")


if __name__ == "__main__":
    report = evaluate()
    print(json.dumps(report, indent=2))
    if report["needs_retrain"]:
        log.info("Starting retraining...")
        r = subprocess.run(["python","train_model.py"], capture_output=True, text=True)
        log.info("Done." if r.returncode==0 else f"Failed:\n{r.stderr}")
    else:
        log.info("Model healthy — no retraining needed.")
