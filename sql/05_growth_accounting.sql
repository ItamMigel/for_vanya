USE food_delivery;

WITH promo_totals AS (
    SELECT
        order_id,
        SUM(discount_amount) AS discount_amount
    FROM promotions
    GROUP BY order_id
),
order_finance AS (
    SELECT
        o.user_id,
        DATEDIFF(DATE(o.order_date), DATE(u.registration_date)) AS day_since_registration,
        d.status,
        o.order_amount,
        (o.merchant_commission_amount + o.service_fee + o.delivery_fee - d.courier_cost - COALESCE(p.discount_amount, 0)) AS contribution_margin
    FROM users u
    LEFT JOIN orders o
        ON u.user_id = o.user_id
    LEFT JOIN deliveries d
        ON o.order_id = d.order_id
    LEFT JOIN promo_totals p
        ON o.order_id = p.order_id
),
session_metrics AS (
    SELECT
        u.user_id,
        MAX(CASE WHEN DATEDIFF(DATE(e.event_date), DATE(u.registration_date)) = 30 THEN 1 ELSE 0 END) AS retained_d30
    FROM users u
    LEFT JOIN events e
        ON u.user_id = e.user_id
       AND e.event_type = 'app_open'
    GROUP BY u.user_id
),
user_30d AS (
    SELECT
        u.user_id,
        u.acquisition_channel,
        MAX(CASE WHEN ofn.day_since_registration <= 7 AND ofn.status <> 'cancelled' THEN 1 ELSE 0 END) AS first_order_d7,
        COALESCE(sm.retained_d30, 0) AS retained_d30,
        ROUND(SUM(CASE WHEN ofn.day_since_registration BETWEEN 0 AND 30 AND ofn.status <> 'cancelled' THEN ofn.order_amount ELSE 0 END), 2) AS gmv_30d,
        ROUND(SUM(CASE WHEN ofn.day_since_registration BETWEEN 0 AND 30 THEN COALESCE(ofn.contribution_margin, 0) ELSE 0 END), 2) AS contribution_margin_30d
    FROM users u
    LEFT JOIN session_metrics sm
        ON u.user_id = sm.user_id
    LEFT JOIN order_finance ofn
        ON u.user_id = ofn.user_id
    GROUP BY u.user_id, u.acquisition_channel, sm.retained_d30
),
channel_spend AS (
    SELECT
        acquisition_channel,
        SUM(spend_amount) AS spend
    FROM marketing_spend
    GROUP BY acquisition_channel
)
SELECT
    u.acquisition_channel,
    COUNT(*) AS users,
    ROUND(100 * AVG(u.first_order_d7), 2) AS first_order_d7_pct,
    ROUND(100 * AVG(u.retained_d30), 2) AS retained_d30_pct,
    ROUND(AVG(u.gmv_30d), 2) AS gmv_30d_per_user,
    ROUND(AVG(u.contribution_margin_30d), 2) AS contribution_margin_30d_per_user,
    ROUND(COALESCE(cs.spend, 0), 2) AS spend_total,
    ROUND(COALESCE(cs.spend, 0) / COUNT(*), 2) AS cac,
    ROUND(AVG(u.contribution_margin_30d) / NULLIF(COALESCE(cs.spend, 0) / COUNT(*), 0), 2) AS margin_payback_30d
FROM user_30d u
LEFT JOIN channel_spend cs
    ON u.acquisition_channel = cs.acquisition_channel
GROUP BY u.acquisition_channel, cs.spend
ORDER BY contribution_margin_30d_per_user DESC;
