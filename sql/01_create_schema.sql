CREATE DATABASE IF NOT EXISTS food_delivery
CHARACTER SET utf8mb4
COLLATE utf8mb4_unicode_ci;

USE food_delivery;

CREATE TABLE IF NOT EXISTS users (
    user_id               INT PRIMARY KEY,
    registration_date     DATETIME NOT NULL,
    city                  VARCHAR(50) NOT NULL,
    age                   TINYINT UNSIGNED NOT NULL,
    gender                ENUM('male', 'female', 'other') NOT NULL,
    device                ENUM('android', 'ios') NOT NULL,
    acquisition_channel   VARCHAR(50) NOT NULL,
    lifecycle_segment     VARCHAR(50) NOT NULL,
    INDEX idx_users_registration_date (registration_date),
    INDEX idx_users_city (city),
    INDEX idx_users_channel (acquisition_channel)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS experiment_assignments (
    assignment_id         BIGINT PRIMARY KEY,
    user_id               INT NOT NULL,
    experiment_name       VARCHAR(100) NOT NULL,
    variant               VARCHAR(50) NOT NULL,
    assigned_at           DATETIME NOT NULL,
    FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE RESTRICT,
    INDEX idx_assignments_experiment (experiment_name, variant),
    INDEX idx_assignments_user (user_id)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS orders (
    order_id                      INT PRIMARY KEY,
    user_id                       INT NOT NULL,
    order_date                    DATETIME NOT NULL,
    city                          VARCHAR(50) NOT NULL,
    order_amount                  DECIMAL(10, 2) NOT NULL,
    service_fee                   DECIMAL(8, 2) NOT NULL,
    delivery_fee                  DECIMAL(8, 2) NOT NULL,
    merchant_commission_amount    DECIMAL(8, 2) NOT NULL,
    FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE RESTRICT,
    INDEX idx_orders_user (user_id),
    INDEX idx_orders_date (order_date),
    INDEX idx_orders_city (city)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS order_items (
    order_item_id          INT PRIMARY KEY,
    order_id               INT NOT NULL,
    item_name              VARCHAR(100) NOT NULL,
    quantity               TINYINT UNSIGNED NOT NULL,
    price                  DECIMAL(8, 2) NOT NULL,
    FOREIGN KEY (order_id) REFERENCES orders(order_id) ON DELETE RESTRICT,
    INDEX idx_order_items_order (order_id)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS deliveries (
    delivery_id             INT PRIMARY KEY,
    order_id                INT NOT NULL,
    delivery_date           DATETIME NOT NULL,
    promised_eta_minutes    INT NOT NULL,
    delivery_time_minutes   INT NOT NULL,
    courier_cost            DECIMAL(8, 2) NOT NULL,
    status                  ENUM('delivered', 'delayed', 'cancelled') NOT NULL,
    is_late                 TINYINT(1) NOT NULL,
    FOREIGN KEY (order_id) REFERENCES orders(order_id) ON DELETE RESTRICT,
    INDEX idx_deliveries_order (order_id),
    INDEX idx_deliveries_status (status)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS payments (
    payment_id              INT PRIMARY KEY,
    order_id                INT NOT NULL,
    payment_date            DATETIME NOT NULL,
    amount                  DECIMAL(10, 2) NOT NULL,
    payment_method          VARCHAR(30) NOT NULL,
    payment_status          ENUM('captured', 'refunded') NOT NULL,
    FOREIGN KEY (order_id) REFERENCES orders(order_id) ON DELETE RESTRICT,
    INDEX idx_payments_order (order_id),
    INDEX idx_payments_status (payment_status)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS promotions (
    promo_id                INT PRIMARY KEY,
    user_id                 INT NOT NULL,
    order_id                INT NOT NULL,
    promo_code              VARCHAR(50) NOT NULL,
    promo_type              VARCHAR(50) NOT NULL,
    discount_amount         DECIMAL(8, 2) NOT NULL,
    promo_date              DATETIME NOT NULL,
    FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE RESTRICT,
    FOREIGN KEY (order_id) REFERENCES orders(order_id) ON DELETE RESTRICT,
    INDEX idx_promotions_user (user_id),
    INDEX idx_promotions_order (order_id)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS events (
    event_id                BIGINT PRIMARY KEY,
    user_id                 INT NOT NULL,
    session_id              BIGINT NOT NULL,
    event_date              DATETIME NOT NULL,
    event_type              VARCHAR(50) NOT NULL,
    FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE RESTRICT,
    INDEX idx_events_user (user_id),
    INDEX idx_events_date (event_date),
    INDEX idx_events_type (event_type)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS marketing_spend (
    spend_id                INT PRIMARY KEY,
    spend_date              DATE NOT NULL,
    acquisition_channel     VARCHAR(50) NOT NULL,
    campaign_name           VARCHAR(100) NOT NULL,
    spend_amount            DECIMAL(10, 2) NOT NULL,
    clicks                  INT NOT NULL,
    installs                INT NOT NULL,
    INDEX idx_marketing_date (spend_date),
    INDEX idx_marketing_channel (acquisition_channel)
) ENGINE=InnoDB;

