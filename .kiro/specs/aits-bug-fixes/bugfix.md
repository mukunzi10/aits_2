# Bugfix Requirements Document

## Introduction

Six bugs were identified across the AITS (AI-powered Intelligent Tourism System) codebase. They span the Flask API backend (`api.py`, `train_model.py`) and the frontend (`index.html`). The bugs range from silent runtime errors that crash endpoints, to a misleading lockout message shown to users, an unreachable admin-creation function, a duplicate function definition, a broken font URL, and a redundant guided-flow step that collects the same data twice.

---

## Bug Analysis

### Current Behavior (Defect)

1.1 WHEN the `/admin/attractions/<attraction_id>` PUT endpoint is called THEN the system raises a `NameError` on the bare name `prof` (referenced before `profiles` is defined in that scope), crashing the request with a 500 error.

1.2 WHEN an admin account is locked after 5 consecutive failed login attempts THEN the system displays the message "Try again in 30 minutes" even though the actual lock duration applied in code is only 1 minute.

1.3 WHEN the application starts THEN the `create_admin` function in `api.py` is silently unreachable because it has no `@app.route` decorator and is defined after `mfa_disable`, making it impossible to call via HTTP.

1.4 WHEN `train_model.py` is imported or executed THEN the `train_all_models` function is defined twice; the second definition overwrites the first, and the duplication causes confusion about which implementation is active.

1.5 WHEN the frontend `index.html` page loads THEN the Google Fonts stylesheet fails to load because the URL contains `css2family=` instead of `css2?family=`, so the `Playfair Display` and `DM Sans` fonts are never applied.

1.6 WHEN a user follows the guided conversation flow THEN the system asks for `visitor_type` twice (steps `visitor_type_first` and `visitor_type`), but only the second answer is passed to the recommendation API, making the first question misleading and the collected data discarded.

---

### Expected Behavior (Correct)

2.1 WHEN the `/admin/attractions/<attraction_id>` PUT endpoint is called THEN the system SHALL load `profiles` from the JSON file before any reference to it, and SHALL return the updated attraction or a 404 without raising a `NameError`.

2.2 WHEN an admin account is locked after 5 consecutive failed login attempts THEN the system SHALL display a lockout message that accurately reflects the actual lock duration set in code (1 minute), or the lock duration SHALL be updated to match the message (30 minutes).

2.3 WHEN an admin needs to be created programmatically THEN the system SHALL expose `create_admin` via a properly decorated route (e.g. `@app.post("/admin/create")`) so it is reachable via HTTP, or the dead function SHALL be removed if it is superseded by the existing default-admin bootstrap logic.

2.4 WHEN `train_model.py` is imported or executed THEN the system SHALL define `train_all_models` exactly once, and the single definition SHALL be the canonical entry point used by `api.py`'s retrain endpoint.

2.5 WHEN the frontend `index.html` page loads THEN the system SHALL request the Google Fonts stylesheet using the correct URL format (`css2?family=...`) so that `Playfair Display` and `DM Sans` are loaded and applied.

2.6 WHEN a user follows the guided conversation flow THEN the system SHALL ask for `visitor_type` only once, and the collected value SHALL be passed to the recommendation API call.

---

### Unchanged Behavior (Regression Prevention)

3.1 WHEN the `/admin/attractions/<attraction_id>` PUT endpoint is called with a valid `attraction_id` and correct admin JWT THEN the system SHALL CONTINUE TO update the attraction profile, write it back to `attraction_profiles.json`, log an audit entry, and return 200.

3.2 WHEN an admin login attempt fails fewer than 5 times THEN the system SHALL CONTINUE TO increment `failed_attempts`, return a 401 with "Invalid credentials", and NOT lock the account.

3.3 WHEN the application starts with no existing admin users THEN the system SHALL CONTINUE TO create the default admin account from environment variables as it does today.

3.4 WHEN `train_all_models` is called from the `/admin/model/retrain` endpoint THEN the system SHALL CONTINUE TO run the full training pipeline and reload the recommendation engine.

3.5 WHEN the frontend page loads without the Google Fonts CDN being reachable THEN the system SHALL CONTINUE TO fall back to the `sans-serif` system font and remain fully functional.

3.6 WHEN a user completes the guided conversation flow and reaches the final step THEN the system SHALL CONTINUE TO fire the recommendation API with all other collected parameters (interests, budget, days, party size, season, accommodation) unchanged.
