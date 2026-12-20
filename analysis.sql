-- Cleaned analytical logic; run against a staging table named applications_raw.
-- Exact duplicate removal should be performed using ROW_NUMBER across all columns.
WITH dedup AS (
  SELECT *, ROW_NUMBER() OVER (PARTITION BY application_id ORDER BY application_id) AS rn
  FROM applications_raw
), clean AS (
  SELECT application_id, CAST(applied_on AS DATE) AS applied_on,
         LOWER(TRIM(role_category)) AS role_category,
         CASE WHEN LOWER(TRIM(work_mode))='on-site' THEN 'on_site' ELSE LOWER(TRIM(work_mode)) END AS work_mode,
         stipend_inr_month, COALESCE(NULLIF(LOWER(TRIM(source)), ''), 'unknown') AS source,
         steps_done, LOWER(TRIM(shortlisted)) AS shortlisted,
         LOWER(TRIM(interviewed)) AS interviewed, LOWER(TRIM(hired)) AS hired,
         days_to_first_reply
  FROM dedup WHERE rn=1
)
-- Q1 overall: hires per 100 applications by source
SELECT source, COUNT(*) AS applications,
       SUM(CASE WHEN hired='yes' THEN 1 ELSE 0 END) AS hires,
       100.0*SUM(CASE WHEN hired='yes' THEN 1 ELSE 0 END)/COUNT(*) AS hires_per_100
FROM clean WHERE source <> 'unknown' GROUP BY source ORDER BY hires_per_100 DESC;

-- Q1 by role: same metric segmented by role category
SELECT role_category, source, COUNT(*) AS applications,
       SUM(CASE WHEN hired='yes' THEN 1 ELSE 0 END) AS hires,
       100.0*SUM(CASE WHEN hired='yes' THEN 1 ELSE 0 END)/COUNT(*) AS hires_per_100
FROM clean WHERE source <> 'unknown' GROUP BY role_category, source
ORDER BY role_category, hires_per_100 DESC;

-- Q2: shortlist rate for all four steps vs fewer
SELECT CASE WHEN steps_done=4 THEN 'All 4 steps' ELSE 'Fewer than 4 steps' END AS step_group,
       COUNT(*) AS applications,
       100.0*SUM(CASE WHEN shortlisted='yes' THEN 1 ELSE 0 END)/COUNT(*) AS shortlist_rate_pct
FROM clean GROUP BY CASE WHEN steps_done=4 THEN 'All 4 steps' ELSE 'Fewer than 4 steps' END;

-- Q3: paid vs unpaid response speed and no-reply share
SELECT CASE WHEN stipend_inr_month>0 THEN 'Paid' ELSE 'Unpaid' END AS paid_status,
       COUNT(*) AS applications, COUNT(days_to_first_reply) AS replied,
       100.0*(COUNT(*)-COUNT(days_to_first_reply))/COUNT(*) AS no_reply_pct,
       AVG(days_to_first_reply) AS mean_reply_days
FROM clean GROUP BY CASE WHEN stipend_inr_month>0 THEN 'Paid' ELSE 'Unpaid' END;
-- For median, use PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY days_to_first_reply)
-- grouped by paid_status, filtering out NULL reply times.
