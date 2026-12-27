-- Question 1
SELECT COUNT(*) AS delivered_orders
        FROM all_orders;

-- Question 2
SELECT
            city,
            ROUND(SUM(net_gmv), 2) AS net_gmv,
            RANK() OVER (
                ORDER BY SUM(net_gmv) DESC
            ) AS city_rank
        FROM post_orders
        GROUP BY city
        ORDER BY city_rank;

-- Question 3
SELECT
            ROUND(
                100.0 * AVG(
                    CASE WHEN hour_band = 'Night'
                    THEN 1.0 ELSE 0.0 END
                ), 2
            ) AS night_order_share_pct
        FROM post_orders;

-- Question 4
SELECT
            hour_band,
            ROUND(AVG(gmv), 2) AS aov
        FROM post_orders
        GROUP BY hour_band;

-- Question 5
SELECT
            hour_band,
            ROUND(
                100.0 * AVG(
                    CASE
                        WHEN delivered_minutes <= promised_minutes
                        THEN 1.0 ELSE 0.0
                    END
                ), 2
            ) AS on_time_pct
        FROM post_orders
        GROUP BY hour_band;

-- Question 6
SELECT
            hour_band,
            COUNT(*) AS orders,
            ROUND(AVG(net_revenue), 2) AS revenue_per_order,
            ROUND(AVG(rider_cost), 2) AS rider_per_order,
            ROUND(AVG(packaging_cost), 2) AS packaging_per_order,
            ROUND(AVG(store_cost), 2) AS store_cost_per_order,
            ROUND(
                AVG(contribution_margin), 2
            ) AS margin_per_order
        FROM post_orders
        GROUP BY hour_band;

-- Question 7
SELECT
            city,
            ROUND(
                AVG(contribution_margin), 2
            ) AS night_margin_per_order
        FROM post_orders
        WHERE hour_band = 'Night'
        GROUP BY city
        ORDER BY AVG(contribution_margin)
        LIMIT 1;

-- Question 8
WITH night_customers AS (
            SELECT
                customer_id,
                COUNT(*) AS night_orders
            FROM post_orders
            WHERE hour_band = 'Night'
            GROUP BY customer_id
        )
        SELECT
            COUNT(*) AS total_night_customers,
            SUM(
                CASE WHEN night_orders >= 2
                THEN 1 ELSE 0 END
            ) AS repeat_customers,
            ROUND(
                100.0 * AVG(
                    CASE WHEN night_orders >= 2
                    THEN 1.0 ELSE 0.0 END
                ), 2
            ) AS repeat_rate_pct
        FROM night_customers;

-- Question 9
SELECT
            hour_band,
            ROUND(
                100.0 * SUM(refund_amount) /
                SUM(gmv), 2
            ) AS refund_rate_pct
        FROM post_orders
        GROUP BY hour_band;

-- Question 10
SELECT value AS duplicates_removed
        FROM audit
        WHERE metric = 'duplicates_removed';

-- Question 11
SELECT value AS raw_utc_rows
        FROM audit
        WHERE metric = 'raw_utc_rows';

-- Question 12
WITH customer_orders AS (
            SELECT
                customer_id,
                COUNT(*) AS night_orders
            FROM post_orders
            WHERE hour_band = 'Night'
            GROUP BY customer_id
        ),
        group_metrics AS (
            SELECT
                e.experiment_group,
                COUNT(*) AS assigned_users,
                SUM(
                    COALESCE(c.night_orders, 0)
                ) AS total_night_orders,
                AVG(
                    COALESCE(c.night_orders, 0)
                ) AS orders_per_user
            FROM experiment e
            LEFT JOIN customer_orders c
                ON e.customer_id = c.customer_id
            GROUP BY e.experiment_group
        )
        SELECT
            experiment_group,
            assigned_users,
            total_night_orders,
            ROUND(orders_per_user, 4) AS orders_per_user,
            ROUND(
                100.0 * (
                    (SELECT orders_per_user
                     FROM group_metrics
                     WHERE experiment_group = 'free_delivery')
                    /
                    (SELECT orders_per_user
                     FROM group_metrics
                     WHERE experiment_group = 'control')
                    - 1
                ), 2
            ) AS lift_pct
        FROM group_metrics;

