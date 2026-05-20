# Data Quality Report
## D2C Customer Churn Intelligence — Part 1

**Snapshot Date:** 2024-06-30  
**Analyst:** Capstone Project  
**Date of Audit:** 2024-07-01

---

## 1. Dataset Overview

| Dataset | Rows | Columns | Null % | Duplicate Rows |
|---|---|---|---|---|
| customers | 3,000 | 7 | 0.00% | 0 |
| orders | 11,088 | 8 | 0.00% | 0 |
| support_tickets | 2,188 | 7 | 0.00% | 0 |
| web_activity | 26,797 | 6 | 0.00% | 0 |
| campaigns | 4,475 | 7 | 0.00% | 0 |
| churn_labels | 3,000 | 5 | 4.96% | 0 |

---

## 2. Missing Values

### churn_labels
| Column | Null Count | Null % | Root Cause |
|---|---|---|---|
| `last_order_date` | 372 | 12.4% | Customers who never placed an order have no last order date — this is **expected and valid** |
| `days_since_last_order` | 372 | 12.4% | Derived from `last_order_date` — same 372 customers |

**Treatment Recommendation:** Fill `recency_days` with `tenure_days` for these customers (they've never ordered; recency = time since acquisition). These 372 customers should be flagged as churned (no purchase ever made).

All other datasets: **No missing values found.**

---

## 3. Duplicate Records

- **No duplicate primary keys** found across any dataset.
- **No duplicate (customer_id, order_date, order_value) combinations** that would indicate double-recorded orders.
- **No duplicate (customer_id, ticket_date, issue_type)** combinations found in support tickets.

---

## 4. Outliers & Invalid Values

### orders.order_value
- Range: ₹5 – ₹1,200 (approximately)
- Mean: ₹79.69 | Median: ₹66.72
- **No zero or negative order values found** ✅
- Orders above ₹500 exist (~2% of orders) — these are legitimate high-value combo purchases, not errors.

### support_tickets.satisfaction_score
- Valid range: 1–5 ✅ No out-of-range values.
- Distribution skews toward 3–4 (modal score = 4).

### support_tickets.resolution_days
- Range: 1–14 days. No negative values. ✅

### web_activity.session_duration_mins
- Range: 0.1 – ~100 mins. Values above 60 mins (~1%) may indicate idle sessions left open. **Recommendation:** Cap at 60 mins or investigate.

### customers.age
- Range: 18–64. All valid. ✅

### orders.discount_applied
- Range: 0–20%. All valid. ✅

---

## 5. Referential Integrity (Join Quality)

| Join | Orphan Records | Status |
|---|---|---|
| orders.customer_id → customers.customer_id | 0 | ✅ Clean |
| support_tickets.customer_id → customers.customer_id | 0 | ✅ Clean |
| web_activity.customer_id → customers.customer_id | 0 | ✅ Clean |
| campaigns.customer_id → customers.customer_id | 0 | ✅ Clean |
| churn_labels.customer_id → customers.customer_id | 0 | ✅ All 3,000 customers labeled |

**All foreign keys are fully referentially intact.**

---

## 6. Business Coverage Gaps

| Issue | Detail | Impact |
|---|---|---|
| 372 customers (12.4%) never ordered | Acquired but never converted | High churn risk by definition |
| 2,188 tickets for 3,000 customers | ~73% of customers never raised a ticket | Ticket signals will be sparse |
| Only 1,492 unique customers in campaigns | 50.3% of customers received no campaign | Campaign signals unavailable for half the base |

---

## 7. Data Leakage Risk Assessment

- ✅ `churn_labels.snapshot_date` = 2024-06-30 for all records
- ✅ All order features in `modeling_snapshot` are aggregated **before** 2024-06-30
- ✅ `days_since_last_order` computed from snapshot date — no leakage
- ⚠️ **WARNING:** Do NOT use `last_order_date` directly as a model feature — it must be converted to `recency_days` first. Using raw dates from after the snapshot would be leakage.

---

## 8. Recommendations Summary

1. **Impute** `recency_days` for 372 zero-order customers with `tenure_days`
2. **Flag** zero-order customers as a separate binary feature `has_any_order`
3. **Cap** `session_duration_mins` at 60 mins before feature engineering
4. **Do not use** `last_order_date` as a raw model feature
5. **Encode** categorical columns (gender, city, channel, loyalty_tier) before modeling
6. **SMOTE or class weighting** may be needed if churn class is imbalanced at model-training time
