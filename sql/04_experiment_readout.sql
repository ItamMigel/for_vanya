USE food_delivery;

WITH onboarding_assignment AS (
    SELECT
        user_id,
        variant
    FROM experiment_assignments
    WHERE experiment_name = 'onboarding_bundle_v1'
),
user_base AS (
    SELECT
        u.user_id,
        u.registration_date,
        u.acquisition_channel,
        u.device,
        a.variant
    FROM users u
    INNER JOIN onboarding_assignment a
        ON u.user_id = a.user_id
),
session_metrics AS (
    SELECT
        ub.user_id,
        MAX(CASE WHEN DATEDIFF(DATE(e.event_date), DATE(ub.registration_date)) = 30 THEN 1 ELSE 0 END) AS retained_d30
    FROM user_base ub
    LEFT JOIN events e
        ON ub.user_id = e.user_id
       AND e.event_type = 'app_open'
       AND DATEDIFF(DATE(e.event_date), DATE(ub.registration_date)) BETWEEN 0 AND 30
    GROUP BY ub.user_id
),
promo_totals AS (
    SELECT
        order_id,
        SUM(discount_amount) AS discount_amount
    FROM promotions
    GROUP BY order_id
),
order_finance AS (
    SELECT
        ub.user_id,
        DATEDIFF(DATE(o.order_date), DATE(ub.registration_date)) AS day_since_registration,
        d.status,
        o.order_amount,
        o.service_fee,
        o.delivery_fee,
        o.merchant_commission_amount,
        d.courier_cost,
        COALESCE(p.discount_amount, 0) AS discount_amount,
        (o.merchant_commission_amount + o.service_fee + o.delivery_fee - d.courier_cost - COALESCE(p.discount_amount, 0)) AS contribution_margin
    FROM user_base ub
    LEFT JOIN orders o
        ON ub.user_id = o.user_id
    LEFT JOIN deliveries d
        ON o.order_id = d.order_id
    LEFT JOIN promo_totals p
        ON o.order_id = p.order_id
    WHERE DATEDIFF(DATE(o.order_date), DATE(ub.registration_date)) BETWEEN 0 AND 30
),
user_metrics AS (
    SELECT
        ub.user_id,
        ub.variant,
        MAX(CASE WHEN ofn.day_since_registration <= 7 AND ofn.status <> 'cancelled' THEN 1 ELSE 0 END) AS first_order_d7,
        COALESCE(sm.retained_d30, 0) AS retained_d30,
        COUNT(CASE WHEN ofn.day_since_registration IS NOT NULL THEN 1 END) AS attempted_orders_30d,
        SUM(CASE WHEN ofn.status = 'cancelled' THEN 1 ELSE 0 END) AS cancelled_orders_30d,
        SUM(CASE WHEN ofn.status <> 'cancelled' THEN 1 ELSE 0 END) AS successful_orders_30d,
        ROUND(SUM(CASE WHEN ofn.status <> 'cancelled' THEN ofn.order_amount ELSE 0 END), 2) AS gmv_30d,
        ROUND(SUM(COALESCE(ofn.discount_amount, 0)), 2) AS discount_30d,
        ROUND(SUM(COALESCE(ofn.contribution_margin, 0)), 2) AS contribution_margin_30d
    FROM user_base ub
    LEFT JOIN session_metrics sm
        ON ub.user_id = sm.user_id
    LEFT JOIN order_finance ofn
        ON ub.user_id = ofn.user_id
    GROUP BY ub.user_id, ub.variant, sm.retained_d30
)
SELECT
    variant,
    COUNT(*) AS users,
    ROUND(100 * AVG(first_order_d7), 2) AS first_order_d7_pct,
    ROUND(100 * AVG(retained_d30), 2) AS retained_d30_pct,
    ROUND(AVG(successful_orders_30d), 2) AS successful_orders_30d_per_user,
    ROUND(AVG(gmv_30d), 2) AS gmv_30d_per_user,
    ROUND(AVG(discount_30d), 2) AS discount_30d_per_user,
    ROUND(AVG(contribution_margin_30d), 2) AS contribution_margin_30d_per_user,
    ROUND(100 * SUM(cancelled_orders_30d) / NULLIF(SUM(attempted_orders_30d), 0), 2) AS cancel_rate_30d_pct
FROM user_metrics
GROUP BY variant
ORDER BY variant;

