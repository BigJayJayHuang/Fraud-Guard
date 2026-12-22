# Team Oscar — Sprint 6 Demo Script
**Course:** Fintech 512 | **Sprint 6 Presentation**
**Presenter roles:** TBD (fill in after Thursday meeting)
**Demo driver:** TBD

---

## Before You Start (Setup Checklist)
- [ ] App is running locally (`python3 app.py`)
- [ ] Browser open to `http://localhost:5000`
- [ ] `creditcard_sample.csv` ready on desktop
- [ ] A second CSV with a recurring transaction ready (same account, same amount, same merchant)
- [ ] Test user account created (or know the login credentials)
- [ ] Screen sharing is working, font size bumped up for visibility

---

## Step 1 — Login
**[Navigate to login page]**

> "Our app requires authentication before any data can be uploaded or analyzed.
> This protects sensitive financial data and ensures each user only sees their own results."

- Type in username and password
- Click **Login**
- Point out: invalid credentials show an error message; rate limiting blocks brute-force attempts (10 tries/minute max)

**[You are now on the dashboard]**

---

## Step 2 — Upload CSV
**[Click the Upload button]**

> "Users upload a transaction CSV file directly through the dashboard.
> The system validates the file format before processing — if headers are wrong or the file type is invalid, a clear error message appears instead of crashing."

- Upload `creditcard_sample.csv`
- Point out the loading indicator while the file processes

> "We validate the data on the backend before running any detection — no silent failures."

---

## Step 3 — View Results Table
**[Results table appears]**

> "Once uploaded, every transaction is analyzed and displayed here.
> There are two layers of fraud detection running simultaneously."

Point out each column:
- **Z-Score / Rule-based flag (`is_flagged`):** traditional statistical method — flags transactions that deviate significantly from normal patterns
- **ML Score (`ml_score`):** raw anomaly score from our Isolation Forest model — lower score means more anomalous
- **Combined flag (`is_flagged_combined`):** a transaction is highlighted if *either* the rule-based OR the ML model flags it, giving us broader coverage
- **Recurring badge:** transactions matching a known pattern (same account, amount ±5%, same merchant, weekly/monthly cadence) show a **"Recurring"** label and are *not* flagged as anomalies

> "By combining rule-based and ML detection, we catch anomalies that either method alone might miss."

---

## Step 4 — Click a Row for Explainability
**[Click on a flagged transaction row]**

> "Transparency is important in fraud detection — you don't just want a flag, you want to know *why* something was flagged."

- Point out the explainability panel that opens
- Show which features contributed to the flag (z-score breakdown, which rules triggered)

> "A fraud analyst can use this to quickly decide whether to investigate further or dismiss the alert."

---

## Step 5 — Add Merchant to Whitelist
**[Click "Add to Whitelist" for a flagged merchant]**

> "Sometimes flagged transactions are actually legitimate — a trusted merchant the user transacts with regularly.
> Our whitelist feature lets users mark merchants as trusted."

- Add the merchant to the whitelist
- Point out the confirmation message

> "Once whitelisted, that merchant's transactions will no longer be flagged in future uploads."

---

## Step 6 — Re-upload and Show Whitelist Working
**[Upload `creditcard_sample.csv` again]**

> "Now watch what happens when we re-upload the same file."

- Point out that the previously flagged merchant is now **absent from the flagged results**

> "The whitelist is applied at detection time — the system actively filters out known-safe merchants before surfacing results to the user."

---

## Step 7 — Recurring Transaction Example
**[Upload the recurring transaction CSV, or point out the recurring badge in current results]**

> "Our system also recognizes recurring transactions — things like monthly subscriptions or weekly transfers.
> These are normal, expected patterns, not fraud."

- Point out the **"Recurring"** badge on the relevant row
- Show that these rows are NOT highlighted as anomalies even if their amounts might otherwise look unusual

> "This reduces false positives significantly — a $500 monthly rent payment shouldn't trigger a fraud alert every month."

---

## Closing Points
> "To summarize what you've seen:
> - Secure login with rate limiting
> - CSV upload with validation
> - Dual-layer detection: rule-based z-scores + Isolation Forest ML model
> - Explainability for every flagged transaction
> - Merchant whitelisting to reduce false positives
> - Recurring transaction recognition
>
> The system is designed to be transparent, user-controlled, and practical for real fraud analysis workflows."

---

## Q&A Prep — Anticipated Questions

**Q: Why use both rule-based and ML detection?**
> Each method catches different things. Rule-based is interpretable and fast; Isolation Forest finds complex anomalies that don't fit simple thresholds. Together they give better coverage.

**Q: How was the Isolation Forest trained?**
> On the Kaggle creditcard dataset. Features include transaction amount, hour of day, and encoded transaction type. Contamination was set to 0.05 (5% expected anomaly rate).

**Q: What happens if someone uploads a bad file?**
> The backend validates headers and file type before processing. The user sees a clear error message — no crash, no silent failure.

**Q: Is user data kept private?**
> Yes — session authentication ensures each user only accesses their own data. The IDOR vulnerability in the whitelist endpoint was fixed this sprint, so users cannot access or modify another user's whitelist.

**Q: What would you improve with more time?**
> Real-time transaction streaming, a more sophisticated ML model (e.g. autoencoder), and email/SMS alerts for high-confidence fraud flags.

---

*Please review and send feedback to Dahlia by end of day Wednesday.*
