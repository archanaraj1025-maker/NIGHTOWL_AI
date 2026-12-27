
-- Q1

SELECT
    COUNT(*) AS cleaned_delivered_orders,
    COUNT(DISTINCT order_id) AS unique_order_ids
FROM orders;


-- Q2

SELECT
    city,

    ROUND(
        SUM(gmv + COALESCE(refund_gmv, 0)),
        2
    ) AS net_gmv_inr,

    COUNT(*) AS delivered_orders

FROM orders

WHERE since_launch = TRUE

GROUP BY city

ORDER BY net_gmv_inr DESC;


-- Q3

SELECT

    COUNT(*) AS total_orders,

    COUNT(*) FILTER (
        WHERE hour_band = 'Night'
    ) AS night_orders,

    COUNT(*) FILTER (
        WHERE hour_band = 'Day'
    ) AS day_orders,

    ROUND(
        100.0 * COUNT(*) FILTER (
            WHERE hour_band = 'Night'
        ) / NULLIF(COUNT(*), 0),
        2
    ) AS night_order_share_pct

FROM orders

WHERE since_launch = TRUE;


-- Q4

SELECT

    hour_band,

    COUNT(*) AS delivered_orders,

    ROUND(
        AVG(gmv),
        2
    ) AS average_gmv_per_order,

    ROUND(
        SUM(gmv),
        2
    ) AS total_gmv

FROM orders

WHERE since_launch = TRUE

GROUP BY hour_band

ORDER BY
    CASE
        WHEN hour_band = 'Night' THEN 1
        ELSE 2
    END;


-- Q5

SELECT

    hour_band,

    COUNT(*) AS total_delivered_orders,

    COUNT(*) FILTER (
        WHERE delivered_minutes IS NOT NULL
          AND promised_minutes IS NOT NULL
    ) AS orders_with_timing_data,

    COUNT(*) FILTER (
        WHERE delivered_minutes <= promised_minutes
    ) AS on_time_orders,

    ROUND(
        100.0 * COUNT(*) FILTER (
            WHERE delivered_minutes <= promised_minutes
        ) / NULLIF(COUNT(*), 0),
        2
    ) AS on_time_pct_all_orders,

    ROUND(
        100.0 * COUNT(*) FILTER (
            WHERE delivered_minutes <= promised_minutes
        ) / NULLIF(
            COUNT(*) FILTER (
                WHERE delivered_minutes IS NOT NULL
                  AND promised_minutes IS NOT NULL
            ),
            0
        ),
        2
    ) AS on_time_pct_timing_available

FROM orders

WHERE since_launch = TRUE

GROUP BY hour_band

ORDER BY
    CASE
        WHEN hour_band = 'Night' THEN 1
        ELSE 2
    END;


-- Q6

WITH order_cost AS (

    SELECT

        hour_band,

        COUNT(*) AS delivered_orders,

        SUM(
            contribution_before_store_cost
        ) AS contribution_before_store_cost

    FROM economics

    WHERE since_launch = TRUE

    GROUP BY hour_band

),

fixed_cost AS (

    SELECT

        SUM(fixed_store_cost)
        AS total_night_store_cost

    FROM store_nights

)

SELECT

    o.hour_band,

    o.delivered_orders,

    ROUND(
        o.contribution_before_store_cost
        -
        CASE
            WHEN o.hour_band = 'Night'
            THEN f.total_night_store_cost
            ELSE 0
        END,
        2
    ) AS contribution_margin_total,

    ROUND(
        (
            o.contribution_before_store_cost
            -
            CASE
                WHEN o.hour_band = 'Night'
                THEN f.total_night_store_cost
                ELSE 0
            END
        ) / NULLIF(o.delivered_orders, 0),
        2
    ) AS contribution_margin_per_order

FROM order_cost o

CROSS JOIN fixed_cost f

ORDER BY
    CASE
        WHEN o.hour_band = 'Night' THEN 1
        ELSE 2
    END;


-- Q7

SELECT

    city,

    delivered_orders,

    ROUND(
        contribution_margin_total,
        2
    ) AS night_contribution_total,

    ROUND(
        contribution_margin_per_order,
        2
    ) AS night_contribution_per_order

FROM city_economics

WHERE hour_band = 'Night'

ORDER BY contribution_margin_per_order ASC

LIMIT 1;


-- Q8

WITH customer_night_orders AS (

    SELECT

        customer_id,

        COUNT(*) AS night_orders

    FROM orders

    WHERE since_launch = TRUE
      AND hour_band = 'Night'

    GROUP BY customer_id

)

SELECT

    COUNT(*) AS customers_with_night_orders,

    COUNT(*) FILTER (
        WHERE night_orders >= 2
    ) AS repeat_night_customers,

    ROUND(
        100.0 * COUNT(*) FILTER (
            WHERE night_orders >= 2
        ) / NULLIF(COUNT(*), 0),
        2
    ) AS night_repeat_rate_pct

FROM customer_night_orders;


-- Q9

SELECT

    hour_band,

    ROUND(
        SUM(gmv),
        2
    ) AS original_gmv,

    ROUND(
        SUM(
            ABS(COALESCE(refund_gmv, 0))
        ),
        2
    ) AS refunded_gmv,

    ROUND(
        100.0 * SUM(
            ABS(COALESCE(refund_gmv, 0))
        ) / NULLIF(SUM(gmv), 0),
        2
    ) AS refund_rate_pct

FROM orders

WHERE since_launch = TRUE

GROUP BY hour_band

ORDER BY
    CASE
        WHEN hour_band = 'Night' THEN 1
        ELSE 2
    END;


-- Q10

WITH metrics AS (

    SELECT

        MAX(
            CASE
                WHEN Metric = 'Exact duplicate rows removed'
                THEN CAST(Value AS INTEGER)
            END
        ) AS exact_duplicate_rows,

        MAX(
            CASE
                WHEN Metric = 'Repeated business rows removed'
                THEN CAST(Value AS INTEGER)
            END
        ) AS repeated_business_rows

    FROM reconciliation

)

SELECT

    exact_duplicate_rows,

    repeated_business_rows,

    exact_duplicate_rows
        + repeated_business_rows
        AS total_duplicate_rows_removed

FROM metrics;


-- Q11

SELECT

    COUNT(*) FILTER (
        WHERE UPPER(
            TRIM(CAST(created_at AS VARCHAR))
        ) LIKE '%Z'
    ) AS raw_utc_timestamp_rows,

    COUNT(*) AS total_raw_rows

FROM raw_orders;


-- Q12

WITH night_orders_per_customer AS (

    SELECT

        customer_id,

        COUNT(*) AS night_orders

    FROM orders

    WHERE since_launch = TRUE
      AND hour_band = 'Night'

    GROUP BY customer_id

),

assigned_users AS (

    SELECT

        a.customer_id,

        a.experiment_group,

        COALESCE(
            n.night_orders,
            0
        ) AS night_orders

    FROM assignments a

    LEFT JOIN night_orders_per_customer n

        ON a.customer_id = n.customer_id

),

group_results AS (

    SELECT

        experiment_group,

        COUNT(*) AS assigned_users,

        SUM(night_orders) AS total_night_orders,

        AVG(night_orders)
            AS night_orders_per_assigned_user

    FROM assigned_users

    GROUP BY experiment_group

),

pivoted AS (

    SELECT

        MAX(
            CASE
                WHEN experiment_group = 'free_delivery'
                THEN assigned_users
            END
        ) AS free_delivery_users,

        MAX(
            CASE
                WHEN experiment_group = 'free_delivery'
                THEN total_night_orders
            END
        ) AS free_delivery_night_orders,

        MAX(
            CASE
                WHEN experiment_group = 'free_delivery'
                THEN night_orders_per_assigned_user
            END
        ) AS free_delivery_orders_per_user,

        MAX(
            CASE
                WHEN experiment_group = 'control'
                THEN assigned_users
            END
        ) AS control_users,

        MAX(
            CASE
                WHEN experiment_group = 'control'
                THEN total_night_orders
            END
        ) AS control_night_orders,

        MAX(
            CASE
                WHEN experiment_group = 'control'
                THEN night_orders_per_assigned_user
            END
        ) AS control_orders_per_user

    FROM group_results

)

SELECT

    free_delivery_users,

    free_delivery_night_orders,

    ROUND(
        free_delivery_orders_per_user,
        4
    ) AS free_delivery_orders_per_user,

    control_users,

    control_night_orders,

    ROUND(
        control_orders_per_user,
        4
    ) AS control_orders_per_user,

    ROUND(
        100.0 * (
            free_delivery_orders_per_user
            - control_orders_per_user
        ) / NULLIF(control_orders_per_user, 0),
        2
    ) AS lift_pct

FROM pivoted;

