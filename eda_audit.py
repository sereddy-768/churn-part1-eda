# ============================================================
# Part 1: Data Audit, EDA & Business Understanding
# D2C Customer Churn Intelligence Capstone
# ============================================================
import pandas as pd
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import seaborn as sns
from datetime import datetime
import warnings, os, json
warnings.filterwarnings('ignore')

OUT  = 'outputs'
DATA = '../data'
os.makedirs(OUT, exist_ok=True)

SNAP = datetime(2024, 6, 30)
COLORS = ['#2D6A4F','#52B788','#95D5B2','#F4A261','#E76F51','#264653','#E9C46A']
sns.set_theme(style='whitegrid', font_scale=1.1)
plt.rcParams.update({'figure.dpi': 150, 'savefig.bbox': 'tight'})

# ─── Load Data ────────────────────────────────────────────────────────────────
print("Loading datasets...")
cust  = pd.read_csv(f'{DATA}/customers.csv',      parse_dates=['acquisition_date'])
ord_  = pd.read_csv(f'{DATA}/orders.csv',         parse_dates=['order_date'])
tick  = pd.read_csv(f'{DATA}/support_tickets.csv',parse_dates=['ticket_date'])
web   = pd.read_csv(f'{DATA}/web_activity.csv',   parse_dates=['session_date'])
camp  = pd.read_csv(f'{DATA}/campaigns.csv',      parse_dates=['campaign_date'])
churn = pd.read_csv(f'{DATA}/churn_labels.csv',   parse_dates=['last_order_date','snapshot_date'])

print(f"customers: {cust.shape}  orders: {ord_.shape}  tickets: {tick.shape}")
print(f"web: {web.shape}  campaigns: {camp.shape}  churn_labels: {churn.shape}")

# ─── DATA QUALITY REPORT ──────────────────────────────────────────────────────
print("\n====== DATA QUALITY REPORT ======\n")
dq_rows = []

def check_df(name, df, date_cols=None, id_col=None):
    row = {'dataset': name, 'rows': len(df), 'cols': len(df.columns)}
    # Missing
    null_pct = df.isnull().mean().mul(100).round(2)
    row['null_columns'] = null_pct[null_pct>0].to_dict()
    row['total_null_pct'] = round(df.isnull().values.mean()*100, 2)
    # Duplicates
    row['duplicate_rows'] = int(df.duplicated().sum())
    if id_col:
        row[f'duplicate_{id_col}'] = int(df[id_col].duplicated().sum())
    # Negative numerics
    neg = {}
    for c in df.select_dtypes(include='number').columns:
        n = int((df[c] < 0).sum())
        if n > 0: neg[c] = n
    row['negative_values'] = neg
    # Date range checks
    if date_cols:
        for dc in date_cols:
            if dc in df.columns:
                row[f'{dc}_min'] = str(df[dc].min())
                row[f'{dc}_max'] = str(df[dc].max())
                future = int((df[dc] > SNAP).sum())
                if future > 0: row[f'{dc}_future_records'] = future
    dq_rows.append(row)
    print(f"[{name}]  rows={len(df)}  nulls={row['total_null_pct']}%  dups={row['duplicate_rows']}")
    if row['null_columns']:
        print(f"  Null cols: {row['null_columns']}")
    if neg:
        print(f"  Negative values: {neg}")
    return row

check_df('customers',       cust,  ['acquisition_date'], 'customer_id')
check_df('orders',          ord_,  ['order_date'],        'order_id')
check_df('support_tickets', tick,  ['ticket_date'],       'ticket_id')
check_df('web_activity',    web,   ['session_date'])
check_df('campaigns',       camp,  ['campaign_date'])
check_df('churn_labels',    churn, ['last_order_date','snapshot_date'], 'customer_id')

# Join quality
all_cust_ids = set(cust['customer_id'])
print(f"\nJoin checks:")
print(f"  orders -> customers: {len(set(ord_['customer_id'])-all_cust_ids)} orphan order customer_ids")
print(f"  tickets -> customers: {len(set(tick['customer_id'])-all_cust_ids)} orphan ticket customer_ids")
print(f"  web -> customers: {len(set(web['customer_id'])-all_cust_ids)} orphan web customer_ids")
print(f"  campaigns -> customers: {len(set(camp['customer_id'])-all_cust_ids)} orphan campaign customer_ids")
print(f"  churn_labels coverage: {churn['customer_id'].nunique()}/{len(cust)} customers labeled")

# Customers with no orders
no_order = all_cust_ids - set(ord_['customer_id'])
print(f"  Customers with 0 orders: {len(no_order)} ({len(no_order)/len(cust)*100:.1f}%)")

# Save DQ report as JSON
with open(f'{OUT}/data_quality_report_raw.json','w') as f:
    json.dump(dq_rows, f, indent=2, default=str)

# ─── CHART 1: Churn distribution + by channel ─────────────────────────────────
fig, axes = plt.subplots(1, 2, figsize=(13, 5))
merged = cust.merge(churn[['customer_id','churned']], on='customer_id')

cnt = churn['churned'].value_counts()
axes[0].pie(cnt, labels=['Active','Churned'], autopct='%1.1f%%',
            colors=[COLORS[1], COLORS[4]], startangle=90,
            wedgeprops={'edgecolor':'white','linewidth':2}, textprops={'fontsize':13})
axes[0].set_title(f'Overall Churn Rate\n(n={len(churn):,})', fontweight='bold', fontsize=13)

cr_ch = merged.groupby('acquisition_channel')['churned'].mean().sort_values()
bars = axes[1].barh(cr_ch.index, cr_ch.values*100, color=COLORS[:len(cr_ch)], edgecolor='white', height=0.6)
axes[1].set_xlabel('Churn Rate (%)', fontsize=11)
axes[1].set_title('Churn Rate by Acquisition Channel', fontweight='bold', fontsize=13)
for bar, v in zip(bars, cr_ch.values):
    axes[1].text(v*100+0.4, bar.get_y()+bar.get_height()/2, f'{v:.1%}', va='center', fontsize=10)
axes[1].set_xlim(0, cr_ch.max()*130)
plt.tight_layout()
plt.savefig(f'{OUT}/chart1_churn_overview.png')
plt.close()
print("\nSaved chart1_churn_overview.png")

# ─── CHART 2: Customer demographics ──────────────────────────────────────────
fig, axes = plt.subplots(1, 3, figsize=(16, 5))
axes[0].hist(cust['age'], bins=20, color=COLORS[0], edgecolor='white', linewidth=0.7)
axes[0].set_xlabel('Age'); axes[0].set_ylabel('Count')
axes[0].set_title('Customer Age Distribution', fontweight='bold')
axes[0].axvline(cust['age'].median(), color=COLORS[4], linestyle='--', linewidth=2,
                label=f'Median={cust["age"].median():.0f}')
axes[0].legend()

gc = cust['gender'].value_counts()
axes[1].bar(gc.index, gc.values, color=COLORS[:3], edgecolor='white', linewidth=0.8)
axes[1].set_ylabel('Count'); axes[1].set_title('Gender Distribution', fontweight='bold')
for i,(idx,v) in enumerate(gc.items()):
    axes[1].text(i, v+15, f'{v:,}', ha='center', fontsize=10)

lt_order = ['Bronze','Silver','Gold','Platinum']
lt = cust['loyalty_tier'].value_counts().reindex(lt_order)
axes[2].bar(lt.index, lt.values, color=COLORS[:4], edgecolor='white', linewidth=0.8)
axes[2].set_ylabel('Count'); axes[2].set_title('Loyalty Tier Distribution', fontweight='bold')
for i,(idx,v) in enumerate(lt.items()):
    axes[2].text(i, v+10, f'{v:,}', ha='center', fontsize=10)

plt.tight_layout()
plt.savefig(f'{OUT}/chart2_customer_demographics.png')
plt.close()
print("Saved chart2_customer_demographics.png")

# ─── CHART 3: Order value + monthly revenue trend ────────────────────────────
fig, axes = plt.subplots(1, 2, figsize=(15, 5))
axes[0].hist(ord_['order_value'], bins=40, color=COLORS[1], edgecolor='white', linewidth=0.5)
axes[0].axvline(ord_['order_value'].median(), color=COLORS[4], linestyle='--', linewidth=2,
                label=f'Median ₹{ord_["order_value"].median():.0f}')
axes[0].axvline(ord_['order_value'].mean(), color=COLORS[0], linestyle='-.', linewidth=2,
                label=f'Mean ₹{ord_["order_value"].mean():.0f}')
axes[0].set_xlabel('Order Value (₹)'); axes[0].set_ylabel('Frequency')
axes[0].set_title('Order Value Distribution', fontweight='bold')
axes[0].legend()

ord_['month'] = ord_['order_date'].dt.to_period('M')
monthly = ord_.groupby('month')['order_value'].agg(['count','sum']).reset_index()
monthly['month_dt'] = monthly['month'].dt.to_timestamp()
ax2 = axes[1].twinx()
axes[1].bar(monthly['month_dt'], monthly['count'], width=20, color=COLORS[1], alpha=0.5, label='Orders')
ax2.plot(monthly['month_dt'], monthly['sum']/1000, color=COLORS[4], linewidth=2, marker='o', markersize=3, label='Revenue')
axes[1].set_ylabel('Order Count'); ax2.set_ylabel('Revenue (₹K)')
axes[1].set_title('Monthly Orders & Revenue', fontweight='bold')
axes[1].legend(loc='upper left'); ax2.legend(loc='upper right')
fig.autofmt_xdate()
plt.tight_layout()
plt.savefig(f'{OUT}/chart3_order_analysis.png')
plt.close()
print("Saved chart3_order_analysis.png")

# ─── CHART 4: Support tickets analysis ───────────────────────────────────────
fig, axes = plt.subplots(1, 3, figsize=(16, 5))
it = tick['issue_type'].value_counts()
axes[0].barh(it.index, it.values, color=COLORS[:len(it)], edgecolor='white')
axes[0].set_xlabel('Count'); axes[0].set_title('Tickets by Issue Type', fontweight='bold')
for i, v in enumerate(it.values): axes[0].text(v+5, i, str(v), va='center', fontsize=9)

rs = tick['resolution_status'].value_counts()
axes[1].pie(rs, labels=rs.index, autopct='%1.1f%%', colors=COLORS[:3],
            wedgeprops={'edgecolor':'white','linewidth':2})
axes[1].set_title('Resolution Status', fontweight='bold')

axes[2].hist(tick['satisfaction_score'], bins=5, color=COLORS[2], edgecolor='white', rwidth=0.8)
axes[2].set_xlabel('Satisfaction Score (1-5)'); axes[2].set_ylabel('Count')
axes[2].set_title(f'CSAT Distribution\nMean={tick["satisfaction_score"].mean():.2f}', fontweight='bold')

plt.tight_layout()
plt.savefig(f'{OUT}/chart4_support_analysis.png')
plt.close()
print("Saved chart4_support_analysis.png")

# ─── CHART 5: Web activity & churn signal ────────────────────────────────────
fig, axes = plt.subplots(1, 3, figsize=(17, 5))
dev = web['device'].value_counts()
axes[0].pie(dev, labels=dev.index, autopct='%1.1f%%', colors=COLORS[:3],
            wedgeprops={'edgecolor':'white','linewidth':2})
axes[0].set_title('Sessions by Device', fontweight='bold')

evt = web['event_type'].value_counts()
axes[1].bar(evt.index, evt.values, color=COLORS[:len(evt)], edgecolor='white')
axes[1].set_ylabel('Count'); axes[1].set_title('Web Event Types', fontweight='bold')
for i,v in enumerate(evt.values): axes[1].text(i, v+50, str(v), ha='center', fontsize=9)

snap_tmp = pd.read_csv(f'{DATA}/modeling_snapshot.csv')
for lbl, grp in snap_tmp.groupby('churned'):
    axes[2].hist(grp['recency_days'].clip(upper=400), bins=30, alpha=0.55,
                 label='Churned' if lbl==1 else 'Active',
                 color=COLORS[4] if lbl==1 else COLORS[1])
axes[2].set_xlabel('Recency (days since last order)')
axes[2].set_ylabel('Count')
axes[2].set_title('Recency Distribution: Active vs Churned', fontweight='bold')
axes[2].legend()
plt.tight_layout()
plt.savefig(f'{OUT}/chart5_web_and_recency.png')
plt.close()
print("Saved chart5_web_and_recency.png")

# ─── CHART 6: Correlation heatmap ────────────────────────────────────────────
num_cols = ['recency_days','frequency','monetary','avg_order_value','return_rate',
            'ticket_count','avg_satisfaction','unresolved_tickets','total_sessions',
            'email_open_rate','conversion_rate','tenure_days','churned']
corr = snap_tmp[num_cols].corr()
fig, ax = plt.subplots(figsize=(13, 10))
mask = np.triu(np.ones_like(corr, dtype=bool))
sns.heatmap(corr, mask=mask, annot=True, fmt='.2f', cmap='RdYlGn_r',
            center=0, ax=ax, linewidths=0.5, annot_kws={'size':9},
            cbar_kws={'shrink':0.8})
ax.set_title('Feature Correlation Heatmap\n(includes churn label)', fontsize=13, fontweight='bold')
plt.tight_layout()
plt.savefig(f'{OUT}/chart6_correlation_heatmap.png')
plt.close()
print("Saved chart6_correlation_heatmap.png")

# ─── CHART 7: Churn by loyalty tier + age group ──────────────────────────────
fig, axes = plt.subplots(1, 2, figsize=(14, 5))
merged2 = snap_tmp.copy()
cr_tier = merged2.groupby('loyalty_tier')['churned'].mean().reindex(['Bronze','Silver','Gold','Platinum'])
bars = axes[0].bar(cr_tier.index, cr_tier.values*100, color=COLORS[:4], edgecolor='white')
axes[0].set_ylabel('Churn Rate (%)'); axes[0].set_title('Churn Rate by Loyalty Tier', fontweight='bold')
for bar, v in zip(bars, cr_tier.values):
    axes[0].text(bar.get_x()+bar.get_width()/2, bar.get_height()+0.3, f'{v:.1%}',
                 ha='center', fontsize=11, fontweight='bold')

cust_snap = cust.merge(churn[['customer_id','churned']], on='customer_id')
cust_snap['age_group'] = pd.cut(cust_snap['age'], bins=[17,25,35,45,55,65],
                                 labels=['18-25','26-35','36-45','46-55','56-65'])
cr_age = cust_snap.groupby('age_group')['churned'].mean()
axes[1].bar(cr_age.index.astype(str), cr_age.values*100, color=COLORS[2], edgecolor='white')
axes[1].set_ylabel('Churn Rate (%)'); axes[1].set_title('Churn Rate by Age Group', fontweight='bold')
for i, v in enumerate(cr_age.values):
    axes[1].text(i, v+0.3, f'{v:.1%}', ha='center', fontsize=10)

plt.tight_layout()
plt.savefig(f'{OUT}/chart7_churn_by_segment.png')
plt.close()
print("Saved chart7_churn_by_segment.png")

# ─── CHART 8: Campaign performance ───────────────────────────────────────────
fig, axes = plt.subplots(1, 2, figsize=(14, 5))
camp_type = camp.groupby('campaign_type')[['opened','clicked','converted']].mean().mul(100)
camp_type.plot(kind='bar', ax=axes[0], color=COLORS[:3], edgecolor='white', rot=0)
axes[0].set_ylabel('Rate (%)'); axes[0].set_title('Campaign Engagement by Type', fontweight='bold')
axes[0].legend(['Open Rate','Click Rate','Conversion Rate'])

camp_name = camp.groupby('campaign_name')[['opened','converted']].mean().mul(100)
camp_name.plot(kind='bar', ax=axes[1], color=[COLORS[1], COLORS[4]], edgecolor='white', rot=25)
axes[1].set_ylabel('Rate (%)'); axes[1].set_title('Open & Conversion by Campaign Name', fontweight='bold')
axes[1].legend(['Open Rate','Conversion Rate'])

plt.tight_layout()
plt.savefig(f'{OUT}/chart8_campaign_performance.png')
plt.close()
print("Saved chart8_campaign_performance.png")

# ─── PRINT BUSINESS STATS ─────────────────────────────────────────────────────
print("\n====== KEY BUSINESS STATISTICS ======")
print(f"Total Customers:           {len(cust):,}")
print(f"Total Orders:              {len(ord_):,}")
print(f"Total Revenue:             ₹{ord_['order_value'].sum():,.0f}")
print(f"Avg Order Value:           ₹{ord_['order_value'].mean():.2f}  (median ₹{ord_['order_value'].median():.2f})")
print(f"Orders per Customer:       {len(ord_)/len(cust):.2f}")
print(f"Overall Churn Rate:        {churn['churned'].mean():.2%}")
print(f"Return Rate:               {ord_['return_flag'].mean():.2%}")
print(f"Ticket Rate (per cust):    {len(tick)/len(cust):.3f}")
print(f"Unresolved Ticket Rate:    {(tick['resolution_status']!='Resolved').mean():.2%}")
print(f"Avg CSAT:                  {tick['satisfaction_score'].mean():.2f}/5")
print(f"Mobile Session Share:      {(web['device']=='mobile').mean():.2%}")
print(f"Customers with 0 orders:   {len(no_order):,} ({len(no_order)/len(cust):.1%})")

print("\n====== CHURN DRIVER COMPARISON ======")
driver_cols = ['recency_days','frequency','monetary','avg_order_value','return_rate',
               'ticket_count','avg_satisfaction','total_sessions','email_open_rate']
drv = snap_tmp.groupby('churned')[driver_cols].mean().round(3).T
drv.columns = ['Active (0)','Churned (1)']
drv['Ratio Churned/Active'] = (drv['Churned (1)']/drv['Active (0)'].replace(0,np.nan)).round(2)
print(drv.to_string())

# Top churn hypotheses
hypotheses = {
    'H1 — High Recency drives churn': f"Churned customers last ordered {snap_tmp[snap_tmp['churned']==1]['recency_days'].mean():.0f} days ago vs {snap_tmp[snap_tmp['churned']==0]['recency_days'].mean():.0f} days for active. See chart5.",
    'H2 — Low purchase frequency signals churn': f"Active customers placed avg {snap_tmp[snap_tmp['churned']==0]['frequency'].mean():.1f} orders vs {snap_tmp[snap_tmp['churned']==1]['frequency'].mean():.1f} for churned. See chart6.",
    'H3 — Paid search / email acquisition = higher churn': f"Channel churn rates differ significantly. See chart1.",
    'H4 — Bronze loyalty tier churns most': f"Bronze tier churn ~{cr_tier['Bronze']:.1%}. Platinum churn ~{cr_tier['Platinum']:.1%}. See chart7.",
    'H5 — Low campaign engagement precedes churn': f"Email open rate: Active {snap_tmp[snap_tmp['churned']==0]['email_open_rate'].mean():.2f} vs Churned {snap_tmp[snap_tmp['churned']==1]['email_open_rate'].mean():.2f}. See chart6.",
    'H6 — High return rate correlates with churn': f"Churned customers have return_rate {snap_tmp[snap_tmp['churned']==1]['return_rate'].mean():.3f} vs {snap_tmp[snap_tmp['churned']==0]['return_rate'].mean():.3f}. See chart6.",
}
print("\n====== CHURN RISK HYPOTHESES ======")
for h, evidence in hypotheses.items():
    print(f"\n{h}:\n  Evidence: {evidence}")

print("\nAll charts and outputs saved to outputs/")
print("Part 1 complete.")
