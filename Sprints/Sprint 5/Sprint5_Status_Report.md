# Sprint 5 Status Report — Team Oscar
**Sprint Dates:** April 4 – April 10, 2026
**Submitted by:** Dahlia
**Submission Date:** April 8, 2026

---

## Sprint Goal
Isolation Forest ML Model + Recurring Transaction Recognition + System Hardening + Full Demo Readiness

---

## Team Member Progress

### Yifan — Data & Models
| Task | Status |
|------|--------|
| Prepare Kaggle creditcard dataset / clean feature matrix (features.csv) | ✅ Complete |
| Implement recurring transaction recognition rule in fraud_detection_service | ✅ Complete |
| Update data/README.md | ✅ Complete |

---

### Tiancheng — Detection Engine & ML
| Task | Status |
|------|--------|
| Train Isolation Forest on features.csv, save as isolation_forest.pkl | ✅ Complete |
| Integrate Isolation Forest into fraud_detection_service (detect_fraud_ml) | ✅ Complete |
| Merge rule-based and ML results (is_flagged_combined) | ✅ Complete |
| Integrate Yifan's recurring rule (exclude is_recurring rows from all flagging) | ✅ Complete |
| Add 2 unit tests for detect_fraud_ml | ✅ Complete |

---

### Siyuan — Frontend & ML Evaluation
| Task | Status |
|------|--------|
| Evaluate Isolation Forest output quality, write evaluation note | ✅ Complete |
| Display ml_score and is_flagged_combined in results table | ✅ Complete |
| Display is_recurring badge on recurring transactions | ✅ Complete |
| Add loading states and error messages for all interactions | ✅ Complete |
| End-to-end test with Jason | ✅ Complete |

---

### Jason — Backend Security
| Task | Status |
|------|--------|
| Add rate limiting to /login (flask-limiter, 10 req/min, 429 on excess) | ✅ Complete |
| Add session authentication check to /detect (401 if no session) | ✅ Complete |
| Fix IDOR in whitelist_controller (403 on user_id mismatch) | ✅ Complete |
| Set Flask debug=False for non-development runs | ✅ Complete |
| Pass ml_score, ml_flagged, is_flagged_combined, is_recurring through /detect | ✅ Complete |

---

### Dahlia — Coordination & Documentation
| Task | Status |
|------|--------|
| Write project README | ✅ Complete |
| Write unit tests for AuthService (7 tests, all passing) | ✅ Complete |
| Write Sprint 6 demo script and share with team | ✅ Complete |
| Write Sprint 5 Status Report | ✅ Complete |

---

## Summary of Completed Work

**Yifan** prepared the cleaned feature matrix (`features.csv`) from the Kaggle creditcard dataset and implemented the recurring transaction recognition rule in `fraud_detection_service`, ensuring recurring transactions are excluded from all fraud flags.

**Tiancheng** trained and saved the Isolation Forest model (`isolation_forest.pkl`), integrated it into the detection service via `detect_fraud_ml`, and merged rule-based and ML results into a combined `is_flagged_combined` field. Unit tests for the ML detection function were added and all tests pass.

**Siyuan** evaluated the Isolation Forest output quality and wrote an evaluation note comparing ML flags to rule-based flags. The frontend was updated to display `ml_score`, `is_flagged_combined`, and a "Recurring" badge for recurring transactions. Loading states and error messages were added across all user interactions. End-to-end demo flow tested and confirmed working with Jason.

**Jason** hardened the backend by adding rate limiting to `/login` (10 requests/minute, 429 on excess), adding session authentication to `/detect` (401 if no valid session), and fixing the IDOR vulnerability in `whitelist_controller` (403 on user_id mismatch). Flask debug mode is now environment-controlled. All new ML fields pass through the `/detect` response correctly.

**Dahlia** wrote the project README with full setup instructions and usage example, implemented 7 AuthService unit tests (all passing), wrote the Sprint 6 demo script and shared it with the team for feedback, and submitted this status report.

---

## Sprint 5 Acceptance Criteria — All Met ✅
- All Sprint 4 acceptance criteria still pass (login → upload → flagged results → explainability → whitelist)
- Isolation Forest model trained, saved, and integrated — `/detect` response includes `ml_score` and `is_flagged_combined`
- Recurring transactions show "Recurring" badge and are NOT flagged as anomalies
- `/detect` without session returns 401; `/whitelist` with wrong user_id returns 403; `/login` rate-limited at 10/min
- A new developer can follow the README and run the app locally without help
- Demo script finalized and shared with every team member

---

## Next Steps
- **Thursday April 10:** Sprint 5 wrap-up meeting — full demo run, confirm acceptance criteria, assign Sprint 6 presentation roles
- **Sprint 6:** Presentation only — no new feature development
