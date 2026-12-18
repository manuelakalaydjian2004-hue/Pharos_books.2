
DROP DATABASE IF EXISTS pharos_books;


CREATE DATABASE pharos_books
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

USE pharos_books;


CREATE TABLE users (
    user_id       INT UNSIGNED     NOT NULL AUTO_INCREMENT,
    full_name     VARCHAR(100)     NOT NULL,
    email         VARCHAR(120)     NOT NULL,
    password_hash VARCHAR(255)     NOT NULL,
    phone         VARCHAR(20)      NULL,
    role          ENUM('admin','customer') NOT NULL DEFAULT 'customer',
    is_active     TINYINT(1)       NOT NULL DEFAULT 1,
    created_at    TIMESTAMP        NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT pk_users        PRIMARY KEY (user_id),
    CONSTRAINT uq_users_email  UNIQUE (email),
    CONSTRAINT ck_users_name   CHECK (CHAR_LENGTH(full_name) >= 2),
    CONSTRAINT ck_users_email  CHECK (email LIKE '%_@_%._%')
) ENGINE = InnoDB;


CREATE TABLE addresses (
    address_id  INT UNSIGNED  NOT NULL AUTO_INCREMENT,
    user_id     INT UNSIGNED  NOT NULL,
    label       VARCHAR(50)   NOT NULL DEFAULT 'Home',
    street      VARCHAR(150)  NOT NULL,
    city        VARCHAR(60)   NOT NULL,
    governorate VARCHAR(60)   NOT NULL,
    is_default  TINYINT(1)    NOT NULL DEFAULT 0,
    CONSTRAINT pk_addresses       PRIMARY KEY (address_id),
    CONSTRAINT fk_addr_user       FOREIGN KEY (user_id) REFERENCES users(user_id)
                                  ON DELETE CASCADE ON UPDATE CASCADE,
    CONSTRAINT ck_addr_street     CHECK (CHAR_LENGTH(street) >= 4),
    CONSTRAINT ck_addr_city       CHECK (CHAR_LENGTH(city) >= 2)
) ENGINE = InnoDB;


CREATE TABLE categories (
    category_id INT UNSIGNED NOT NULL AUTO_INCREMENT,
    name        VARCHAR(60)  NOT NULL,
    description VARCHAR(255) NULL,
    CONSTRAINT pk_categories    PRIMARY KEY (category_id),
    CONSTRAINT uq_categories_nm UNIQUE (name)
) ENGINE = InnoDB;


CREATE TABLE suppliers (
    supplier_id    INT UNSIGNED NOT NULL AUTO_INCREMENT,
    name           VARCHAR(100) NOT NULL,
    contact_person VARCHAR(100) NULL,
    phone          VARCHAR(30)  NULL,
    email          VARCHAR(120) NULL,
    city           VARCHAR(60)  NULL,
    address        VARCHAR(200) NULL,
    CONSTRAINT pk_suppliers PRIMARY KEY (supplier_id)
) ENGINE = InnoDB;


CREATE TABLE products (
    product_id    INT UNSIGNED  NOT NULL AUTO_INCREMENT,
    title         VARCHAR(150)  NOT NULL,
    author        VARCHAR(100)  NULL,
    isbn          VARCHAR(13)   NULL,
    category_id   INT UNSIGNED  NOT NULL,
    supplier_id   INT UNSIGNED  NOT NULL,
    description   TEXT          NULL,
    price         DECIMAL(10,2) NOT NULL,
    stock_qty     INT           NOT NULL DEFAULT 0,
    reorder_level INT           NOT NULL DEFAULT 5,
    is_active     TINYINT(1)    NOT NULL DEFAULT 1,
    image_path    VARCHAR(255)  NULL,
    created_at    TIMESTAMP     NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT pk_products        PRIMARY KEY (product_id),
    CONSTRAINT uq_products_isbn   UNIQUE (isbn),
    CONSTRAINT fk_prod_category   FOREIGN KEY (category_id) REFERENCES categories(category_id)
                                  ON DELETE RESTRICT ON UPDATE CASCADE,
    CONSTRAINT fk_prod_supplier   FOREIGN KEY (supplier_id) REFERENCES suppliers(supplier_id)
                                  ON DELETE RESTRICT ON UPDATE CASCADE,
    CONSTRAINT ck_prod_price      CHECK (price >= 0),
    CONSTRAINT ck_prod_stock      CHECK (stock_qty >= 0),
    CONSTRAINT ck_prod_reorder    CHECK (reorder_level >= 0),
    CONSTRAINT ck_prod_title      CHECK (CHAR_LENGTH(title) >= 2),
    CONSTRAINT ck_prod_isbn_len   CHECK (isbn IS NULL OR CHAR_LENGTH(isbn) IN (10, 13))
) ENGINE = InnoDB;

CREATE INDEX idx_products_stock ON products(stock_qty);


CREATE TABLE supplier_orders (
    supplier_order_id INT UNSIGNED NOT NULL AUTO_INCREMENT,
    supplier_id       INT UNSIGNED NOT NULL,
    status            ENUM('pending','received','cancelled') NOT NULL DEFAULT 'pending',
    created_at        TIMESTAMP    NOT NULL DEFAULT CURRENT_TIMESTAMP,
    expected_date     DATE         NULL,
    received_at       DATETIME     NULL,
    notes             VARCHAR(255) NULL,
    CONSTRAINT pk_supplier_orders  PRIMARY KEY (supplier_order_id),
    CONSTRAINT fk_sorder_supplier  FOREIGN KEY (supplier_id) REFERENCES suppliers(supplier_id)
                                   ON DELETE RESTRICT ON UPDATE CASCADE
) ENGINE = InnoDB;


    so_item_id        INT UNSIGNED  NOT NULL AUTO_INCREMENT,
    supplier_order_id INT UNSIGNED  NOT NULL,
    product_id        INT UNSIGNED  NOT NULL,
    qty_ordered       INT           NOT NULL,
    unit_cost         DECIMAL(10,2) NOT NULL DEFAULT 0,
    qty_received      INT           NOT NULL DEFAULT 0,
    CONSTRAINT pk_so_items        PRIMARY KEY (so_item_id),
    CONSTRAINT uq_so_items_line   UNIQUE (supplier_order_id, product_id),
    CONSTRAINT fk_soi_order       FOREIGN KEY (supplier_order_id) REFERENCES supplier_orders(supplier_order_id)
                                  ON DELETE CASCADE ON UPDATE CASCADE,
    CONSTRAINT fk_soi_product     FOREIGN KEY (product_id) REFERENCES products(product_id)
                                  ON DELETE RESTRICT ON UPDATE CASCADE,
    CONSTRAINT ck_soi_qty_ord     CHECK (qty_ordered > 0),
    CONSTRAINT ck_soi_qty_recv    CHECK (qty_received >= 0 AND qty_received <= qty_ordered),
    CONSTRAINT ck_soi_cost        CHECK (unit_cost >= 0)
) ENGINE = InnoDB;


CREATE TABLE promo_codes (
    promo_id        INT UNSIGNED  NOT NULL AUTO_INCREMENT,
    code            VARCHAR(30)   NOT NULL,
    discount_percent DECIMAL(5,2) NOT NULL,
    min_order_total DECIMAL(10,2) NOT NULL DEFAULT 0,
    max_discount    DECIMAL(10,2) NULL,
    valid_from      DATE          NOT NULL,
    valid_to        DATE          NOT NULL,
    usage_limit     INT UNSIGNED  NULL,  -- NULL = unlimited
    times_used      INT UNSIGNED  NOT NULL DEFAULT 0,
    is_active       TINYINT(1)    NOT NULL DEFAULT 1,
    CONSTRAINT pk_promo_codes    PRIMARY KEY (promo_id),
    CONSTRAINT uq_promo_code     UNIQUE (code),
    CONSTRAINT ck_promo_percent  CHECK (discount_percent > 0 AND discount_percent <= 100),
    CONSTRAINT ck_promo_min      CHECK (min_order_total >= 0),
    CONSTRAINT ck_promo_dates    CHECK (valid_to >= valid_from),
    CONSTRAINT ck_promo_used     CHECK (times_used >= 0)
) ENGINE = InnoDB;


CREATE TABLE cart_items (
    cart_item_id INT UNSIGNED NOT NULL AUTO_INCREMENT,
    user_id      INT UNSIGNED NOT NULL,
    product_id   INT UNSIGNED NOT NULL,
    qty          INT          NOT NULL,
    added_at     TIMESTAMP    NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT pk_cart_items    PRIMARY KEY (cart_item_id),
    CONSTRAINT uq_cart_product  UNIQUE (user_id, product_id),
    CONSTRAINT fk_cart_user     FOREIGN KEY (user_id) REFERENCES users(user_id)
                                ON DELETE CASCADE ON UPDATE CASCADE,
    CONSTRAINT fk_cart_product  FOREIGN KEY (product_id) REFERENCES products(product_id)
                                ON DELETE CASCADE ON UPDATE CASCADE,
    CONSTRAINT ck_cart_qty      CHECK (qty > 0)
) ENGINE = InnoDB;


CREATE TABLE orders (
    order_id        INT UNSIGNED  NOT NULL AUTO_INCREMENT,
    user_id         INT UNSIGNED  NOT NULL,
    address_id      INT UNSIGNED  NOT NULL,
    status          ENUM('pending','paid','shipped','delivered','cancelled')
                                  NOT NULL DEFAULT 'paid',
    subtotal        DECIMAL(10,2) NOT NULL,
    discount_amount DECIMAL(10,2) NOT NULL DEFAULT 0,
    total           DECIMAL(10,2) NOT NULL,
    promo_id        INT UNSIGNED  NULL,
    ordered_at      TIMESTAMP     NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT pk_orders        PRIMARY KEY (order_id),
    CONSTRAINT fk_orders_user   FOREIGN KEY (user_id) REFERENCES users(user_id)
                                ON DELETE RESTRICT ON UPDATE CASCADE,
    CONSTRAINT fk_orders_addr   FOREIGN KEY (address_id) REFERENCES addresses(address_id)
                                ON DELETE RESTRICT ON UPDATE CASCADE,
    CONSTRAINT fk_orders_promo  FOREIGN KEY (promo_id) REFERENCES promo_codes(promo_id)
                                ON DELETE SET NULL ON UPDATE CASCADE,
    CONSTRAINT ck_orders_subtotal  CHECK (subtotal >= 0),
    CONSTRAINT ck_orders_discount  CHECK (discount_amount >= 0),
    CONSTRAINT ck_orders_total     CHECK (total >= 0)
) ENGINE = InnoDB;

CREATE INDEX idx_orders_status ON orders(status);
CREATE INDEX idx_orders_date   ON orders(ordered_at);


CREATE TABLE order_items (
    order_item_id INT UNSIGNED  NOT NULL AUTO_INCREMENT,
    order_id      INT UNSIGNED  NOT NULL,
    product_id    INT UNSIGNED  NOT NULL,
    qty           INT           NOT NULL,
    unit_price    DECIMAL(10,2) NOT NULL,
    CONSTRAINT pk_order_items   PRIMARY KEY (order_item_id),
    CONSTRAINT fk_oi_order      FOREIGN KEY (order_id) REFERENCES orders(order_id)
                                ON DELETE CASCADE ON UPDATE CASCADE,
    CONSTRAINT fk_oi_product    FOREIGN KEY (product_id) REFERENCES products(product_id)
                                ON DELETE RESTRICT ON UPDATE CASCADE,
    CONSTRAINT ck_oi_qty        CHECK (qty > 0),
    CONSTRAINT ck_oi_price      CHECK (unit_price >= 0)
) ENGINE = InnoDB;


CREATE TABLE payments (
    payment_id INT UNSIGNED  NOT NULL AUTO_INCREMENT,
    order_id   INT UNSIGNED  NOT NULL,
    method     ENUM('card','cash_on_delivery') NOT NULL,
    amount     DECIMAL(10,2) NOT NULL,
    status     ENUM('paid','pending','failed') NOT NULL DEFAULT 'paid',
    paid_at    DATETIME      NULL,
    CONSTRAINT pk_payments     PRIMARY KEY (payment_id),
    CONSTRAINT uq_pay_order    UNIQUE (order_id),
    CONSTRAINT fk_pay_order    FOREIGN KEY (order_id) REFERENCES orders(order_id)
                               ON DELETE CASCADE ON UPDATE CASCADE,
    CONSTRAINT ck_pay_amount   CHECK (amount >= 0)
) ENGINE = InnoDB;


CREATE OR REPLACE VIEW v_low_stock AS
SELECT p.product_id,
       p.title,
       p.author,
       c.name  AS category,
       s.supplier_id,
       s.name  AS supplier,
       p.stock_qty,
       p.reorder_level,
       (p.reorder_level - p.stock_qty) AS suggested_qty
FROM products p
JOIN categories c ON c.category_id = p.category_id
JOIN suppliers  s ON s.supplier_id = p.supplier_id
WHERE p.is_active = 1
  AND p.stock_qty < p.reorder_level;


CREATE OR REPLACE VIEW v_best_sellers AS
SELECT p.product_id,
       p.title,
       p.author,
       SUM(oi.qty)                AS total_qty_sold,
       SUM(oi.qty * oi.unit_price) AS total_revenue
FROM order_items oi
JOIN orders   o ON o.order_id   = oi.order_id
JOIN products p ON p.product_id = oi.product_id
WHERE o.status <> 'cancelled'
GROUP BY p.product_id, p.title, p.author
ORDER BY total_qty_sold DESC;


CREATE OR REPLACE VIEW v_top_customers AS
SELECT u.user_id,
       u.full_name,
       u.email,
       COUNT(o.order_id) AS order_count,
       SUM(o.total)      AS total_spent
FROM orders o
JOIN users u ON u.user_id = o.user_id
WHERE o.status <> 'cancelled'
GROUP BY u.user_id, u.full_name, u.email
ORDER BY total_spent DESC;


CREATE OR REPLACE VIEW v_sales_monthly AS
SELECT DATE_FORMAT(o.ordered_at, '%Y-%m') AS month,
       COUNT(o.order_id)                  AS orders_count,
       SUM(o.total)                       AS revenue
FROM orders o
WHERE o.status <> 'cancelled'
GROUP BY DATE_FORMAT(o.ordered_at, '%Y-%m')
ORDER BY month;


CREATE OR REPLACE VIEW v_promo_usage AS
SELECT pr.promo_id,
       pr.code,
       pr.discount_percent,
       pr.usage_limit,
       pr.times_used,
       COUNT(o.order_id)                       AS orders_using,
       COALESCE(SUM(o.discount_amount), 0)     AS total_discount_given
FROM promo_codes pr
LEFT JOIN orders o ON o.promo_id = pr.promo_id AND o.status <> 'cancelled'
GROUP BY pr.promo_id, pr.code, pr.discount_percent, pr.usage_limit, pr.times_used
ORDER BY orders_using DESC;

-- Supplier orders awaiting confirmation (pending supplier orders report)
CREATE OR REPLACE VIEW v_pending_supplier_orders AS
SELECT so.supplier_order_id,
       s.name                        AS supplier,
       so.status,
       so.created_at,
       so.expected_date,
       COUNT(soi.so_item_id)         AS line_count,
       COALESCE(SUM(soi.qty_ordered), 0)                       AS total_units,
       COALESCE(SUM(soi.qty_ordered * soi.unit_cost), 0)       AS estimated_cost
FROM supplier_orders so
JOIN suppliers s ON s.supplier_id = so.supplier_id
LEFT JOIN supplier_order_items soi ON soi.supplier_order_id = so.supplier_order_id
WHERE so.status = 'pending'
GROUP BY so.supplier_order_id, s.name, so.status, so.created_at, so.expected_date
ORDER BY so.created_at;


DELIMITER $$

-- 4.1 Guard: product stock can never become negative on UPDATE
DROP TRIGGER IF EXISTS trg_products_bu_stock_guard $$
CREATE TRIGGER trg_products_bu_stock_guard
BEFORE UPDATE ON products
FOR EACH ROW
BEGIN
    IF NEW.stock_qty < 0 THEN
        SIGNAL SQLSTATE '45000'
        SET MESSAGE_TEXT = 'Stock cannot be negative';
    END IF;
END $$

DROP TRIGGER IF EXISTS trg_order_items_bi_stock_guard $$
CREATE TRIGGER trg_order_items_bi_stock_guard
BEFORE INSERT ON order_items
FOR EACH ROW
BEGIN
    DECLARE v_stock INT;
    SELECT stock_qty INTO v_stock
    FROM products
    WHERE product_id = NEW.product_id;

    IF v_stock IS NULL OR v_stock < NEW.qty THEN
        SIGNAL SQLSTATE '45000'
        SET MESSAGE_TEXT = 'Insufficient stock for this order line';
    END IF;
END $$


DROP TRIGGER IF EXISTS trg_orders_bi_promo_guard $$
CREATE TRIGGER trg_orders_bi_promo_guard
BEFORE INSERT ON orders
FOR EACH ROW
BEGIN
    DECLARE v_cnt   INT;
    DECLARE v_active TINYINT;
    DECLARE v_from  DATE;
    DECLARE v_to    DATE;
    DECLARE v_limit INT;
    DECLARE v_used  INT;
    DECLARE v_min   DECIMAL(10,2);

    IF NEW.promo_id IS NOT NULL THEN
        SELECT COUNT(*), MAX(is_active), MIN(valid_from), MAX(valid_to),
               MIN(usage_limit), MAX(times_used), MAX(min_order_total)
          INTO v_cnt, v_active, v_from, v_to, v_limit, v_used, v_min
        FROM promo_codes
        WHERE promo_id = NEW.promo_id;

        IF v_cnt = 0 THEN
            SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Promo code not found';
        END IF;
        IF v_active = 0 THEN
            SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Promo code is not active';
        END IF;
        IF CURDATE() < v_from OR CURDATE() > v_to THEN
            SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Promo code is outside its validity dates';
        END IF;
        IF v_limit IS NOT NULL AND v_used >= v_limit THEN
            SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Promo code usage limit reached';
        END IF;
        IF NEW.subtotal < v_min THEN
            SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Order total does not meet the promo minimum';
        END IF;
    END IF;
END $$


DROP TRIGGER IF EXISTS trg_orders_ai_promo_usage $$
CREATE TRIGGER trg_orders_ai_promo_usage
AFTER INSERT ON orders
FOR EACH ROW
BEGIN
    IF NEW.promo_id IS NOT NULL THEN
        UPDATE promo_codes
        SET times_used = times_used + 1
        WHERE promo_id = NEW.promo_id;
    END IF;
END $$


DROP PROCEDURE IF EXISTS sp_receive_supplier_order $$

CREATE PROCEDURE sp_receive_supplier_order (
    IN p_supplier_order_id INT UNSIGNED
)
BEGIN
    DECLARE v_status VARCHAR(20);

    DECLARE CONTINUE HANDLER FOR NOT FOUND SET v_status = NULL;

    SELECT status INTO v_status
    FROM supplier_orders
    WHERE supplier_order_id = p_supplier_order_id;

    IF v_status IS NULL THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Supplier order not found';
    ELSEIF v_status = 'received' THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Supplier order already received';
    ELSEIF v_status = 'cancelled' THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Supplier order was cancelled';
    ELSE
        START TRANSACTION;

        UPDATE supplier_order_items
        SET qty_received = qty_ordered
        WHERE supplier_order_id = p_supplier_order_id;

        UPDATE products p
        JOIN supplier_order_items soi ON soi.product_id = p.product_id
        SET p.stock_qty = p.stock_qty + soi.qty_ordered
        WHERE soi.supplier_order_id = p_supplier_order_id;

        UPDATE supplier_orders
        SET status = 'received',
            received_at = NOW()
        WHERE supplier_order_id = p_supplier_order_id;

        COMMIT;
    END IF;
END $$

DELIMITER $$