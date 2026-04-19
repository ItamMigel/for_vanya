USE food_delivery;

SET FOREIGN_KEY_CHECKS = 0;

TRUNCATE TABLE marketing_spend;
TRUNCATE TABLE events;
TRUNCATE TABLE promotions;
TRUNCATE TABLE payments;
TRUNCATE TABLE deliveries;
TRUNCATE TABLE order_items;
TRUNCATE TABLE orders;
TRUNCATE TABLE experiment_assignments;
TRUNCATE TABLE users;

SET FOREIGN_KEY_CHECKS = 1;

-- Set the absolute path to the generated CSV directory before running this script.
-- Example:
-- SET @data_dir = '/Users/your_name/food-delivery-retention-analysis/data';
SET @data_dir = '/absolute/path/to/data';

-- Make sure LOCAL INFILE is enabled in the MySQL client.
-- Example connection flag:
-- mysql --local-infile=1 -u root -p food_delivery

SET @sql = CONCAT(
    "LOAD DATA LOCAL INFILE '", @data_dir, "/users.csv' ",
    "INTO TABLE users ",
    "FIELDS TERMINATED BY ',' ENCLOSED BY '\"' ",
    "LINES TERMINATED BY '\\n' ",
    "IGNORE 1 ROWS ",
    "(user_id, registration_date, city, age, gender, device, acquisition_channel, lifecycle_segment)"
);
PREPARE stmt FROM @sql; EXECUTE stmt; DEALLOCATE PREPARE stmt;

SET @sql = CONCAT(
    "LOAD DATA LOCAL INFILE '", @data_dir, "/experiment_assignments.csv' ",
    "INTO TABLE experiment_assignments ",
    "FIELDS TERMINATED BY ',' ENCLOSED BY '\"' ",
    "LINES TERMINATED BY '\\n' ",
    "IGNORE 1 ROWS ",
    "(assignment_id, user_id, experiment_name, variant, assigned_at)"
);
PREPARE stmt FROM @sql; EXECUTE stmt; DEALLOCATE PREPARE stmt;

SET @sql = CONCAT(
    "LOAD DATA LOCAL INFILE '", @data_dir, "/orders.csv' ",
    "INTO TABLE orders ",
    "FIELDS TERMINATED BY ',' ENCLOSED BY '\"' ",
    "LINES TERMINATED BY '\\n' ",
    "IGNORE 1 ROWS ",
    "(order_id, user_id, order_date, city, order_amount, service_fee, delivery_fee, merchant_commission_amount)"
);
PREPARE stmt FROM @sql; EXECUTE stmt; DEALLOCATE PREPARE stmt;

SET @sql = CONCAT(
    "LOAD DATA LOCAL INFILE '", @data_dir, "/order_items.csv' ",
    "INTO TABLE order_items ",
    "FIELDS TERMINATED BY ',' ENCLOSED BY '\"' ",
    "LINES TERMINATED BY '\\n' ",
    "IGNORE 1 ROWS ",
    "(order_item_id, order_id, item_name, quantity, price)"
);
PREPARE stmt FROM @sql; EXECUTE stmt; DEALLOCATE PREPARE stmt;

SET @sql = CONCAT(
    "LOAD DATA LOCAL INFILE '", @data_dir, "/deliveries.csv' ",
    "INTO TABLE deliveries ",
    "FIELDS TERMINATED BY ',' ENCLOSED BY '\"' ",
    "LINES TERMINATED BY '\\n' ",
    "IGNORE 1 ROWS ",
    "(delivery_id, order_id, delivery_date, promised_eta_minutes, delivery_time_minutes, courier_cost, status, is_late)"
);
PREPARE stmt FROM @sql; EXECUTE stmt; DEALLOCATE PREPARE stmt;

SET @sql = CONCAT(
    "LOAD DATA LOCAL INFILE '", @data_dir, "/payments.csv' ",
    "INTO TABLE payments ",
    "FIELDS TERMINATED BY ',' ENCLOSED BY '\"' ",
    "LINES TERMINATED BY '\\n' ",
    "IGNORE 1 ROWS ",
    "(payment_id, order_id, payment_date, amount, payment_method, payment_status)"
);
PREPARE stmt FROM @sql; EXECUTE stmt; DEALLOCATE PREPARE stmt;

SET @sql = CONCAT(
    "LOAD DATA LOCAL INFILE '", @data_dir, "/promotions.csv' ",
    "INTO TABLE promotions ",
    "FIELDS TERMINATED BY ',' ENCLOSED BY '\"' ",
    "LINES TERMINATED BY '\\n' ",
    "IGNORE 1 ROWS ",
    "(promo_id, user_id, order_id, promo_code, promo_type, discount_amount, promo_date)"
);
PREPARE stmt FROM @sql; EXECUTE stmt; DEALLOCATE PREPARE stmt;

SET @sql = CONCAT(
    "LOAD DATA LOCAL INFILE '", @data_dir, "/events.csv' ",
    "INTO TABLE events ",
    "FIELDS TERMINATED BY ',' ENCLOSED BY '\"' ",
    "LINES TERMINATED BY '\\n' ",
    "IGNORE 1 ROWS ",
    "(event_id, user_id, session_id, event_date, event_type)"
);
PREPARE stmt FROM @sql; EXECUTE stmt; DEALLOCATE PREPARE stmt;

SET @sql = CONCAT(
    "LOAD DATA LOCAL INFILE '", @data_dir, "/marketing_spend.csv' ",
    "INTO TABLE marketing_spend ",
    "FIELDS TERMINATED BY ',' ENCLOSED BY '\"' ",
    "LINES TERMINATED BY '\\n' ",
    "IGNORE 1 ROWS ",
    "(spend_id, spend_date, acquisition_channel, campaign_name, spend_amount, clicks, installs)"
);
PREPARE stmt FROM @sql; EXECUTE stmt; DEALLOCATE PREPARE stmt;

SELECT 'users' AS table_name, COUNT(*) AS row_count FROM users
UNION ALL
SELECT 'experiment_assignments', COUNT(*) FROM experiment_assignments
UNION ALL
SELECT 'orders', COUNT(*) FROM orders
UNION ALL
SELECT 'order_items', COUNT(*) FROM order_items
UNION ALL
SELECT 'deliveries', COUNT(*) FROM deliveries
UNION ALL
SELECT 'payments', COUNT(*) FROM payments
UNION ALL
SELECT 'promotions', COUNT(*) FROM promotions
UNION ALL
SELECT 'events', COUNT(*) FROM events
UNION ALL
SELECT 'marketing_spend', COUNT(*) FROM marketing_spend
ORDER BY table_name;

