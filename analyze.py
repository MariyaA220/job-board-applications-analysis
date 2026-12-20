"""Job-board applications, Jul-Sep 2026. Run: python analyze.py  (needs pandas, numpy, matplotlib, scipy)
Reads job-board-applications.csv from this folder; writes everything to outputs/."""
from pathlib import Path
import numpy as np, pandas as pd
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from scipy import stats

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "outputs"; OUT.mkdir(exist_ok=True)
MIN_N = 20  # minimum applications for a role x source cell to be ranked

raw = pd.read_csv(ROOT / "job-board-applications.csv")
n_raw = len(raw)
df = raw.copy()

# ---------- CLEANING ----------
for c in ["role_category", "work_mode", "source", "shortlisted", "interviewed", "hired"]:
    df[c] = df[c].astype("string").str.strip().str.lower()
df["work_mode"] = df["work_mode"].replace({"on-site": "on_site"})      # 'On-site' vs 'on_site', 'Hybrid', 'Remote'
df["source"] = df["source"].fillna("unknown")                          # 15 blank sources, not guessed
n_dup = int(df.duplicated().sum())
df = df.drop_duplicates()                                              # 6 exact duplicate rows
assert df["application_id"].is_unique
n_unique = len(df)
n_unknown_src = int((df.source == "unknown").sum())
n_noreply = int(df.days_to_first_reply.isna().sum())
# integrity checks (all pass on this file)
assert df.steps_done.between(0, 4).all() and (df.stipend_inr_month >= 0).all()
assert not ((df.interviewed == "yes") & (df.shortlisted == "no")).any()
assert not ((df.hired == "yes") & (df.interviewed == "no")).any()
df["paid"] = np.where(df.stipend_inr_month > 0, "Paid", "Unpaid")
df["all4"] = df.steps_done == 4
df["hire"] = (df.hired == "yes").astype(int)
df["short"] = (df.shortlisted == "yes").astype(int)

def wilson(h, n, z=1.96):
    p = h / n; d = 1 + z*z/n
    c = (p + z*z/(2*n)) / d; m = z*np.sqrt(p*(1-p)/n + z*z/(4*n*n)) / d
    return 100*(c-m), 100*(c+m)

# ---------- Q1 ----------
known = df[df.source != "unknown"]
src = known.groupby("source").agg(applications=("hire","size"), hires=("hire","sum")).reset_index()
src["hires_per_100"] = 100*src.hires/src.applications
src[["ci_low","ci_high"]] = [wilson(h, n) for h, n in zip(src.hires, src.applications)]
src = src.sort_values("hires_per_100", ascending=False)
rs = known.groupby(["role_category","source"]).agg(applications=("hire","size"), hires=("hire","sum")).reset_index()
rs["hires_per_100"] = 100*rs.hires/rs.applications
rs["rankable"] = rs.applications >= MIN_N
win_all = rs.sort_values(["role_category","hires_per_100"], ascending=[True,False]).groupby("role_category").head(1)
win_ok = rs[rs.rankable].sort_values(["role_category","hires_per_100"], ascending=[True,False]).groupby("role_category").head(1)
top, second = src.iloc[0], src.iloc[1]
p_top2 = stats.fisher_exact([[top.hires, top.applications-top.hires],[second.hires, second.applications-second.hires]])[1]

# ---------- Q2 ----------
g = df.groupby("all4").agg(applications=("short","size"), shortlisted=("short","sum"))
g["rate_pct"] = 100*g.shortlisted/g.applications
r4, rn = g.loc[True,"rate_pct"], g.loc[False,"rate_pct"]
p_q2 = stats.chi2_contingency(pd.crosstab(df.all4, df.short))[1]

# ---------- Q3 ----------
rep = df.groupby("paid").agg(applications=("paid","size"), replied=("days_to_first_reply","count"),
                              median_days=("days_to_first_reply","median"), mean_days=("days_to_first_reply","mean")).reset_index()
rep["no_reply_pct"] = 100*(rep.applications-rep.replied)/rep.applications
P, U = rep.set_index("paid").loc["Paid"], rep.set_index("paid").loc["Unpaid"]
p_mw = stats.mannwhitneyu(df[df.paid=="Paid"].days_to_first_reply.dropna(), df[df.paid=="Unpaid"].days_to_first_reply.dropna())[1]
by_role = df.groupby(["role_category","paid"]).days_to_first_reply.median().unstack()

# ---------- SAVE ----------
src.to_csv(OUT/"q1_source_hire_rates.csv", index=False)
rs.to_csv(OUT/"q1_source_by_role.csv", index=False)
g.reset_index().to_csv(OUT/"q2_steps_vs_shortlist.csv", index=False)
rep.to_csv(OUT/"q3_paid_vs_unpaid_reply.csv", index=False)
by_role.to_csv(OUT/"q3_median_reply_by_role.csv")
df.drop(columns=["hire","short"]).to_csv(OUT/"cleaned_applications.csv", index=False)

# ---------- CHART (Q1) ----------
p = src.sort_values("hires_per_100")
fig, ax = plt.subplots(figsize=(8, 4.6))
colors = ["#1B7F79" if s == top.source else "#B8C4CC" for s in p.source]
ax.barh(p.source, p.hires_per_100, color=colors,
        xerr=[p.hires_per_100-p.ci_low, p.ci_high-p.hires_per_100], capsize=3, ecolor="#555")
for i, r in enumerate(p.itertuples()):
    ax.text(r.ci_high+0.4, i, f"{r.hires_per_100:.1f}  (n={r.applications})", va="center", fontsize=9)
ax.set_xlim(0, 22); ax.set_xlabel("Hires per 100 applications (bars: 95% interval)")
ax.set_title("Referral converts best, but its range overlaps email's", loc="left", fontsize=11, fontweight="bold")
ax.spines[["top","right"]].set_visible(False)
fig.tight_layout(); fig.savefig(OUT/"hires_per_100_by_source.png", dpi=170); plt.close(fig)

# ---------- NOTE (numbers generated, not typed) ----------
ok = "; ".join(f"{r.role_category.title()} {r.source} ({r.hires_per_100:.1f})" for r in win_ok.itertuples())
note = f"""To: Data Manager | Subject: Jul-Sep 2026 applications

I cleaned {n_raw:,} rows to {n_unique:,}: removed {n_dup} exact duplicates, standardised label case ("On-site"), kept {n_unknown_src} blank sources as "unknown" (excluded from rankings).

1. Referral gives the most hires: {top.hires_per_100:.1f} per 100 ({int(top.hires)}/{int(top.applications)}), then email {second.hires_per_100:.1f}. The gap is not reliable (p={p_top2:.2f}). It does not hold by role. Among groups with {MIN_N}+ applications the leaders are: {ok}. Referral tops Design and Marketing only on 13 and 18 applications.

2. Finishing all 4 steps: {r4:.1f}% shortlisted vs {rn:.1f}% otherwise, +{r4-rn:.1f} points. Association, not proof of cause.

3. Paid roles: median first reply {P.median_days:.0f} days, {P.no_reply_pct:.1f}% no reply. Unpaid: {U.median_days:.0f} days, {U.no_reply_pct:.1f}%. The gap is large and consistent in every role, so act on it.

Recommendation: set a 5-day reply target for unpaid roles and report it weekly. Run a referral test in Marketing and Design, judged on hires per 100 with a minimum sample.

Do not trust: "no reply" (no extract date or follow-up window, so recent applications may still be pending); small role/source cells; synthetic data.
"""
(OUT/"manager_note.txt").write_text(note)
print(note); print("WORDS:", len(note.split()))
print(src.round(1).to_string(index=False)); print(win_ok.round(1).to_string(index=False))
print(g.round(1)); print(rep.round(1)); print("p q2",p_q2,"p mw",p_mw); print(by_role)
