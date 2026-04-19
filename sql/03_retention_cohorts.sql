USE food_delivery;

WITH onboarding_assignment AS (
    SELECT
        user_id,
        variant
    FROM experiment_assignments
    WHERE experiment_name = 'onboarding_bundle_v1'
),
cohort_users AS (
    SELECT
        u.user_id,
        u.acquisition_channel,
        a.variant,
        DATE(u.registration_date) AS registration_day,
        DATE_SUB(DATE(u.registration_date), INTERVAL WEEKDAY(u.registration_date) DAY) AS cohort_week
    FROM users u
    LEFT JOIN onboarding_assignment a
        ON u.user_id = a.user_id
),
activity_days AS (
    SELECT DISTINCT
        c.user_id,
        c.cohort_week,
        c.acquisition_channel,
        c.variant,
        DATEDIFF(DATE(e.event_date), c.registration_day) AS day_since_registration
    FROM cohort_users c
    INNER JOIN events e
        ON c.user_id = e.user_id
    WHERE e.event_type = 'app_open'
      AND DATEDIFF(DATE(e.event_date), c.registration_day) BETWEEN 0 AND 30
),
cohort_sizes AS (
    SELECT
        cohort_week,
        acquisition_channel,
        variant,
        COUNT(*) AS cohort_size
    FROM cohort_users
    GROUP BY cohort_week, acquisition_channel, variant
)
SELECT
    c.cohort_week,
    c.acquisition_channel,
    c.variant,
    s.cohort_size,
    ROUND(100 * COUNT(DISTINCT CASE WHEN c.day_since_registration = 1 THEN c.user_id END) / s.cohort_size, 2) AS retention_d1_pct,
    ROUND(100 * COUNT(DISTINCT CASE WHEN c.day_since_registration = 7 THEN c.user_id END) / s.cohort_size, 2) AS retention_d7_pct,
    ROUND(100 * COUNT(DISTINCT CASE WHEN c.day_since_registration = 14 THEN c.user_id END) / s.cohort_size, 2) AS retention_d14_pct,
    ROUND(100 * COUNT(DISTINCT CASE WHEN c.day_since_registration = 30 THEN c.user_id END) / s.cohort_size, 2) AS retention_d30_pct
FROM activity_days c
INNER JOIN cohort_sizes s
    ON c.cohort_week = s.cohort_week
   AND c.acquisition_channel = s.acquisition_channel
   AND c.variant = s.variant
GROUP BY c.cohort_week, c.acquisition_channel, c.variant, s.cohort_size
HAVING s.cohort_size >= 150
ORDER BY c.cohort_week, c.acquisition_channel, c.variant;

