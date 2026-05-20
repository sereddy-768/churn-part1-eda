# Part 1: Data Audit, EDA & Business Understanding
## D2C Customer Churn Intelligence Capstone

### Overview
Complete data audit, exploratory analysis, churn-risk hypothesis identification, and business memo for a D2C personal-care brand with 3,000 customers.

### How to Run

```bash
pip install -r requirements.txt

# Option 1: Run as Jupyter notebook (recommended)
jupyter notebook eda_audit.ipynb

# Option 2: Run as Python script
python eda_audit.py
```

> **Data path:** Place the 7 CSV files in a `../data/` folder relative to this directory, OR update `DATA = '../data'` in the notebook to point to your local data folder.

### Required Outputs (all in `outputs/`)

| File | Description |
|---|---|
| `eda_audit.ipynb` | Main notebook with all analysis |
| `outputs/data_quality_report.md` | Full data quality audit |
| `outputs/business_memo.md` | Business memo for leadership |
| `outputs/chart1_churn_overview.png` | Churn rate + by channel |
| `outputs/chart2_customer_demographics.png` | Age, gender, loyalty tier |
| `outputs/chart3_order_analysis.png` | Order value + monthly trend |
| `outputs/chart4_support_analysis.png` | Ticket types, resolution, CSAT |
| `outputs/chart5_web_and_recency.png` | Recency distribution + device split |
| `outputs/chart6_correlation_heatmap.png` | Feature correlations incl. churn |
| `outputs/chart7_churn_by_segment.png` | Churn by loyalty tier and age |
| `outputs/chart8_campaign_performance.png` | Campaign open/click/conversion rates |

### Key Findings

- **52.67% churn rate** across 3,000 customers
- **Recency is the #1 churn driver** — churned customers last ordered 305 days ago vs 36 days for active (8.4× gap)
- **372 customers (12.4%) never purchased** after acquisition — guaranteed churn
- **29.6% of support tickets unresolved** — must be cleared before campaigns
- **Paid search** acquisition channel shows highest churn propensity
- **Bronze loyalty tier** (40% of base) churns at same rate as Platinum — programme not differentiating

### Dataset
- customers.csv — 3,000 rows
- orders.csv — 11,088 rows
- support_tickets.csv — 2,188 rows
- web_activity.csv — 26,797 rows
- campaigns.csv — 4,475 rows
- churn_labels.csv — 3,000 rows (snapshot: 2024-06-30)
