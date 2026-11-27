-- id: DQ-18
-- name: usage_date_timezone_boundary
-- category: data-quality
-- severity: major
-- technique: SQLite date modifiers for timezone conversion
-- rule: usage_date (local billing day, UTC+3) must equal the local date derived from usage_ts (UTC). Expected result: 0 rows.
--
-- Why it matters: events between 21:00 and 23:59 UTC already belong to the next
-- local day. If the loader takes the UTC date, usage lands on the wrong day and,
-- at a month end, on the wrong invoice period.
SELECT usage_id AS entity_id,
       subscription_id,
       usage_ts,
       usage_date                    AS stored_local_date,
       DATE(usage_ts, '+3 hours')    AS expected_local_date
FROM usage_records
WHERE usage_date <> DATE(usage_ts, '+3 hours');
