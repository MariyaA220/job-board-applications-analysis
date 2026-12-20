# Cleaning log

Raw file: 1,206 rows. Final clean dataset: 1,200 unique applications.

| Issue | Count | Fix | Reason |
|---|---|---|---|
| Duplicate application_id (exact duplicate rows) | 6 (A100227, A100274, A100497, A100972, A101102, A101161) | Drop duplicates, keep first | Double-counts applications and hires |
| `work_mode` label variants | 9 rows (4 `On-site`, 3 `Hybrid`, 2 `Remote`) | Lowercase; `on-site` → `on_site` | Prevents split groups |
| Blank `source` | 15 rows | Label `unknown`; excluded from source rankings, not dropped | Dropping would bias denominators; guessing would invent data |
| Blank `days_to_first_reply` | 236 raw, 234 after dedup | Keep as missing (no reply recorded) | Filling 0 would look like an instant reply |
| `stipend_inr_month` = 0 | 469 raw, 466 after dedup | Flag as unpaid (paid = stipend > 0); not missing | 0 means unpaid, the Q3 comparison group |
| `steps_done` outside 0–4 | 0 | No fix needed | – |
| Negative stipend or reply days | 0 | No fix needed | – |
| Interview without shortlist, or hire without interview | 0 | No fix needed | – |
