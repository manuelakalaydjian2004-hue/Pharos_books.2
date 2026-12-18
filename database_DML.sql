-- ============================================================================
--  Pharos Books - E-Commerce Order Processing System
--  Introduction to Database Systems - Fall 2026 - Alexandria National University
--
--  database_DML.sql : Data Manipulation Language script (sample data)
--  Fills the database with enough rows to demo EVERY feature:
--    A1 products            A2 stock / low stock    A3 supplier orders
--    A4 promo codes         A5 reports
--    C1 account             C2 search               C3 cart
--    C4 checkout + promo    C5 past orders
--
--  IMPORTANT: all of this data is fictional sample data, created for the
--  demo only. All demo accounts use the password: 123456
--
--  Run AFTER database_DDL.sql with:  mysql -u root -p < database_DML.sql
-- ============================================================================

USE pharos_books;

-- ---------------------------------------------------------------------------
-- 1. USERS  (2 admins + 8 customers, password for all: 123456)
-- ---------------------------------------------------------------------------
INSERT INTO users (user_id, full_name, email, password_hash, phone, role) VALUES
(1,  'Sara Adel',     'admin@pharosbooks.com',   'scrypt:32768:8:1$cKILF5WLzcpus196$876ca3510ebeb847c4047abe69ee2bdd0f2c576e804b7ca2c2dc84ef966c8d3f15d808adf58f45b0aaa563bc29e8263a9e9c47e2326fff5d8d1679c2b73b4cae', '01001112233', 'admin'),
(2,  'Omar Khaled',   'omar.admin@pharosbooks.com', 'scrypt:32768:8:1$sbrx01Q8unRd99bM$0e64cc62813821254dd9381c53f10bbfe33f557c7505c77296600afadde612113f302f8e75b9d344afba62c56f4cbb52643d10121a37b1aec2c8788803371d40', '01002223344', 'admin'),
(3,  'Aya Mohamed',   'aya@example.com',         'scrypt:32768:8:1$892cJzRlYZPZzqKj$c46e808f33b66b39144da77bdfdfd41850384ff29ea23c32be89c2ab3d59b099d4d70a05a5448fae8450f1abdaf561a5c505db142dc3bc5a0a33014aa391bb7a', '01012345678', 'customer'),
(4,  'Kareem Tarek',  'kareem@example.com',      'scrypt:32768:8:1$g3DVZDwF0zp9Gx6O$f8ee6ea13388874108b5aa3df8a025ea0012e5206671ebc958f9ef2a7d691f074a0770da353de1ce4e51eac0159867dce6b45ae83e8cd4f4b7394cee8593b3fc', '01023456789', 'customer'),
(5,  'Mona Samir',    'mona@example.com',        'scrypt:32768:8:1$SMylenpw1kE3lFWs$a40b3b141b58369966bdc42b501c7cdb0c40f50b2f5284c460271cf918e06d0853cd341ede587d63a6133ef60331118ab2feaa4772d35b8656a11622909d5d45', '01034567890', 'customer'),
(6,  'Youssef Hisham','youssef@example.com',     'scrypt:32768:8:1$CQni6aVcWMhiHFtY$34b7be4cbbcbad8ee93a0945055191e1831f2e08ea5638e2bcb2d6e621820c566a4f0bbaad8bdd30b5ed75d531d758b311c1c92d9b8f68a618b580668b891aee', '01045678901', 'customer'),
(7,  'Nour Adham',    'nour@example.com',        'scrypt:32768:8:1$6hBHC5a80NqjMVYo$4e573e8578ea23b08097340a71dd88ed999dba055154c9fd09439ea82f20ed227042110f3bf7706e9a9855c592b35d018a14610ad34047997d22cde45f10789f', '01056789012', 'customer'),
(8,  'Hany Fathy',    'hany@example.com',        'scrypt:32768:8:1$JoQOxn5osjJomKUA$d458f92ae3a41c74e743a526037d3c86b723ff648ebbfa9aa9bea9159d590e14d4b6d20c88519ce163b87ac5b2179ee3caa3bee78eacfd886dfab82f7ef66868', '01067890123', 'customer'),
(9,  'Salma Ibrahim', 'salma@example.com',       'scrypt:32768:8:1$3IH25Meyb03ohpTt$5c413d55c94c44424d207abcf4ec1ccb22410ae452318c4b6f9b1d35aa044570e8b67ebe4d951f0a809c0ae8e5f8ca9c6f62f08fa9659117cc4132afc14cb598', '01078901234', 'customer'),
(10, 'Tamer Wael',    'tamer@example.com',       'scrypt:32768:8:1$J2Z2xDnxQ3uMhA3f$f6abc45ee43654c5185a3dbe2ee2178566b75905f9db0ce5d1fb9c42b5bdeaef9aeada5008c78cada4b82e700d6dea0d9247eb1c3b7ba60987c1e6eae9fa1dde', '01089012345', 'customer');

-- ---------------------------------------------------------------------------
-- 2. ADDRESSES (note: user 8 Hany has NO address yet - demo of "add address"
--    from the profile page before checkout)
-- ---------------------------------------------------------------------------
INSERT INTO addresses (address_id, user_id, label, street, city, governorate, is_default) VALUES
(1, 3, 'Home',   '13 El Geish Road, Smouha',   'Alexandria', 'Alexandria',        1),
(2, 3, 'Work',   'Smart Village, Km 28 Cairo-Alex Rd', '6th of October', 'Giza', 0),
(3, 4, 'Home',   '22 Abou Qir Street, Mandara','Alexandria', 'Alexandria',        1),
(4, 5, 'Home',   '5 Talaat Harb Street, Downtown', 'Cairo',  'Cairo',             1),
(5, 6, 'Home',   '7 El Nasr Street, Gleem',    'Alexandria', 'Alexandria',        1),
(6, 6, 'Summer', 'Villa 12, El Ain El Sokhna Rd', 'Ain Sokhna', 'Suez',          0),
(7, 7, 'Home',   '40 Corniche El Nil, Maadi',  'Cairo',      'Cairo',             1),
(8, 9, 'Home',   '18 Gamasa Street, Tower 3',  'Mansoura',   'Dakahlia',          1),
(9,10, 'Home',   '9 Sultan Hussein Street',    'Alexandria', 'Alexandria',        1);

-- ---------------------------------------------------------------------------
-- 3. CATEGORIES
-- ---------------------------------------------------------------------------
INSERT INTO categories (category_id, name, description) VALUES
(1, 'Fiction',           'Novels and short story collections'),
(2, 'Computer Science',  'Programming, databases and software engineering'),
(3, 'History',           'History of Egypt and the world'),
(4, 'Children''s Books', 'Stories and picture books for kids'),
(5, 'Self-Development',  'Productivity, study skills and personal finance'),
(6, 'Science',           'Popular science, nature and physics');

-- ---------------------------------------------------------------------------
-- 4. SUPPLIERS
-- ---------------------------------------------------------------------------
INSERT INTO suppliers (supplier_id, name, contact_person, phone, email, city, address) VALUES
(1, 'Nile Book Distribution',     'Hassan Gamal',  '01211122233', 'sales@nilebooks.example',    'Cairo',      'Industrial Zone, Abbasiya'),
(2, 'Alexandria House of Books',  'Rasha Nabil',   '01222233344', 'orders@ahb.example',         'Alexandria', '38 Fouad Street, Attarin'),
(3, 'Global Tech Media',          'Peter Wassef',  '01233344455', 'supply@gtm.example',         'Cairo',      'Smart Village, 6th of October'),
(4, 'Delta Print & Press',        'Amira Sadek',   '01244455566', 'info@deltapress.example',    'Tanta',      'El Geish Street, Tanta');

-- ---------------------------------------------------------------------------
-- 5. PRODUCTS (24 books)
--    Low-stock rows (stock_qty < reorder_level): 2, 7, 11, 14, 21
--    Out-of-stock rows (stock_qty = 0):          5, 23
--    image_path points at a cover image shipped in website/static/covers/
--    (cover files: covers/p<id>.jpg). Uploads land in website/static/uploads/.
-- ---------------------------------------------------------------------------
INSERT INTO products (product_id, title, author, isbn, category_id, supplier_id, description, price, stock_qty, reorder_level, image_path) VALUES
(1,  'The Nile Sisters',              'Laila Fouad',     '9789770100001', 1, 1, 'Two sisters grow up on the banks of the Nile in 1960s Egypt.', 180.00, 45, 10, 'covers/p1.jpg'),
(2,  'A Voice from Alexandria',       'Omar Elsherif',   '9789770100002', 1, 2, 'Letters between a poet and the sea city he left behind.',       220.00,  8, 10, 'covers/p2.jpg'),
(3,  'Python Programming in Practice','Mariam Adel',     '9789770100003', 2, 3, 'Hands-on Python projects with worked examples and exercises.', 450.00, 32,  8, 'covers/p3.jpg'),
(4,  'Data & Databases Made Simple',  'Yassin Hosny',    '9789770100004', 2, 3, 'An introduction to relational databases, SQL and normalization.', 380.00, 15, 10, 'covers/p4.jpg'),
(5,  'Web Engineering Basics',        'Dana Rashad',     '9789770100005', 2, 3, 'From HTTP to HTML: how the web really works.',                 320.00,  0,  5, 'covers/p5.jpg'),
(6,  'A History of Modern Egypt',     'Kamal Fahmy',     '9789770100006', 3, 2, 'Egypt from 1800 to the present day, told through its people.', 260.00, 22,  5, 'covers/p6.jpg'),
(7,  'Lighthouses of the World',      'Ibrahim Nosir',   '9789770100007', 3, 2, 'The great lighthouses of history, from Pharos to today.',      190.00,  3,  6, 'covers/p7.jpg'),
(8,  'The Little Lighthouse Keeper',  'Hanan Zaki',      '9789770100008', 4, 1, 'A brave girl keeps the harbor light on during a storm.',       120.00, 40, 12, 'covers/p8.jpg'),
(9,  'Tiny Explorers Atlas',          'Rania Habib',     '9789770100009', 4, 1, 'A colorful first atlas for curious children.',                 140.00, 18,  6, 'covers/p9.jpg'),
(10, 'Deep Work Habits',             'Sherif Magdi',    '9789770100010', 5, 4, 'Practical focus habits for students and professionals.',       200.00, 26,  8, 'covers/p10.jpg'),
(11, 'The Focused Student',           'Nada Salah',      '9789770100011', 5, 4, 'Study systems that survive exam season.',                      160.00,  9, 10, 'covers/p11.jpg'),
(12, 'Cosmos and Cotton',             'Fekry Ashour',    '9789770100012', 6, 4, 'A tour of the night sky as seen from the Egyptian desert.',    240.00, 14,  5, 'covers/p12.jpg'),
(13, 'Algorithms Unlocked Daily',     'Habiba Emad',     '9789770100013', 2, 3, 'One algorithm a day, explained with everyday examples.',       410.00, 11,  8, 'covers/p13.jpg'),
(14, 'Ships of the Pharos Era',       'Ziad Kamal',      '9789770100014', 3, 2, 'Trade and navigation in the ancient Mediterranean.',           230.00,  6,  8, 'covers/p14.jpg'),
(15, 'Stories for Bedtime',           'Yara Yassin',     '9789770100015', 4, 1, 'Thirty short calming stories for the end of the day.',         110.00, 35, 10, 'covers/p15.jpg'),
(16, 'Clean Code Habits',             'Mostafa Amin',    '9789770100016', 2, 3, 'Writing code your teammates will actually enjoy reading.',     480.00, 20,  6, 'covers/p16.jpg'),
(17, 'Gardens of Sinai',              'Mahmoud Rifaat',  '9789770100017', 1, 1, 'A family saga set between Cairo and Sinai.',                   210.00, 17,  5, 'covers/p17.jpg'),
(18, 'Physics of Everyday Things',    'Salma Farid',     '9789770100018', 6, 4, 'Why toasters, kettles and bicycles behave the way they do.',   250.00, 12,  5, 'covers/p18.jpg'),
(19, 'Money Basics for Beginners',    'Amr Zaki',        '9789770100019', 5, 4, 'Budgeting and saving for a first salary.',                     150.00, 28,  8, 'covers/p19.jpg'),
(20, 'The Alexandria Letters',        'Farida Kamel',    '9789770100020', 1, 2, 'An epistolary novel of love and exile in the 1940s.',          195.00, 25,  5, 'covers/p20.jpg'),
(21, 'Islands of the Red Sea',        'Hazem Fouad',     '9789770100021', 6, 4, 'Reefs, mangroves and the life around them.',                   270.00,  4,  6, 'covers/p21.jpg'),
(22, 'Machine Learning First Steps',  'Ola Nabil',       '9789770100022', 2, 3, 'Your first models, from linear regression to clustering.',     520.00, 13,  6, 'covers/p22.jpg'),
(23, 'Grandmother''s Tales',          'Doaa Fahim',      '9789770100023', 4, 1, 'Twelve folk tales retold for young readers.',                  130.00,  0,  5, 'covers/p23.jpg'),
(24, 'Cairo Nights Cookbook',         'Hoda Mansour',    '9789770100024', 5, 4, 'Street food classics to cook at home.',                        175.00, 21,  5, 'covers/p24.jpg');

-- ---------------------------------------------------------------------------
-- 6. PROMO CODES (A4)
--    SAVE10 / WELCOME15 are active today; EXPIRED5 is out of date;
--    INACTIVE20 was disabled by the admin (is_active = 0).
--    times_used starts at 0: the trg_orders_ai_promo_usage trigger keeps it
--    up to date automatically while the historical orders below are inserted.
-- ---------------------------------------------------------------------------
INSERT INTO promo_codes (promo_id, code, discount_percent, min_order_total, max_discount, valid_from, valid_to, usage_limit, times_used, is_active) VALUES
(1, 'SAVE10',     10.00, 300.00, 100.00, '2026-01-01', '2026-12-31', 100,  0, 1),
(2, 'WELCOME15',  15.00, 500.00, 200.00, '2026-01-01', '2026-12-31',  50,  0, 1),
(3, 'EXPIRED5',    5.00,   0.00, NULL,   '2025-06-01', '2025-12-31', NULL, 0, 1),
(4, 'INACTIVE20', 20.00,   0.00, NULL,   '2026-01-01', '2027-01-31', NULL, 0, 0);

-- ---------------------------------------------------------------------------
-- 7. SUPPLIER ORDERS (A2 / A3)
--    SO1 already received (historical); SO2 and SO3 are PENDING (used by the
--    "confirm arrival" demo); SO4 was cancelled.
-- ---------------------------------------------------------------------------
INSERT INTO supplier_orders (supplier_order_id, supplier_id, status, created_at, expected_date, received_at, notes) VALUES
(1, 1, 'received', '2026-09-10 09:30:00', '2026-09-15', '2026-09-15 11:00:00', 'Autumn children''s restock'),
(2, 3, 'pending',  '2026-11-20 14:10:00', '2026-12-24', NULL, 'CS titles restock before January semester'),
(3, 2, 'pending',  '2026-12-08 10:00:00', '2026-12-28', NULL, 'Low-stock fiction and history titles'),
(4, 4, 'cancelled','2026-10-02 16:45:00', '2026-10-20', NULL, 'Supplier could not deliver - cancelled');

INSERT INTO supplier_order_items (supplier_order_id, product_id, qty_ordered, unit_cost, qty_received) VALUES
(1,  8, 30, 60.00, 30),
(1, 15, 25, 55.00, 25),
(1,  1, 20, 90.00, 20),
(2,  3, 20, 225.00, 0),
(2, 13, 15, 205.00, 0),
(2, 16, 10, 240.00, 0),
(2, 22, 10, 260.00, 0),
(3,  2, 12, 110.00, 0),
(3,  7, 10,  95.00, 0),
(3, 14, 12, 115.00, 0),
(4, 10, 20, 100.00, 0);

-- ---------------------------------------------------------------------------
-- 8. HISTORICAL ORDERS (C5 + data behind the A5 reports)
--    10 orders spread over Aug-Dec 2026, some using promo codes.
-- ---------------------------------------------------------------------------
INSERT INTO orders (order_id, user_id, address_id, status, subtotal, discount_amount, total, promo_id, ordered_at) VALUES
(1,   3, 1, 'delivered', 500.00,   0.00, 500.00, NULL, '2026-08-14 10:15:00'),
(2,   4, 3, 'shipped',   380.00,   0.00, 380.00, NULL, '2026-09-02 17:40:00'),
(3,   5, 4, 'delivered', 350.00,  35.00, 315.00,    1, '2026-09-25 12:05:00'),
(4,   6, 5, 'delivered', 930.00, 139.50, 790.50,    2, '2026-10-10 19:30:00'),
(5,   7, 7, 'pending',   400.00,   0.00, 400.00, NULL, '2026-10-21 08:55:00'),
(6,   9, 8, 'delivered', 490.00,   0.00, 490.00, NULL, '2026-11-05 13:20:00'),
(7,   3, 1, 'shipped',   625.00,  62.50, 562.50,    1, '2026-11-18 21:10:00'),
(8,  10, 9, 'paid',      520.00,   0.00, 520.00, NULL, '2026-11-30 15:45:00'),
(9,   5, 4, 'pending',   460.00,   0.00, 460.00, NULL, '2026-12-06 11:35:00'),
(10,  4, 3, 'delivered', 790.00,  79.00, 711.00,    1, '2026-12-12 09:50:00');

INSERT INTO order_items (order_id, product_id, qty, unit_price) VALUES
(1,  1, 2, 180.00),
(1,  9, 1, 140.00),
(2,  4, 1, 380.00),
(3,  8, 2, 120.00),
(3, 15, 1, 110.00),
(4, 16, 1, 480.00),
(4,  3, 1, 450.00),
(5, 10, 2, 200.00),
(6, 12, 1, 240.00),
(6, 18, 1, 250.00),
(7, 20, 1, 195.00),
(7, 17, 1, 210.00),
(7,  2, 1, 220.00),
(8, 22, 1, 520.00),
(9, 19, 2, 150.00),
(9, 11, 1, 160.00),
(10, 13, 1, 410.00),
(10,  4, 1, 380.00);


INSERT INTO payments (order_id, method, amount, status, paid_at) VALUES
(1,  'card',            500.00, 'paid',    '2026-08-14 10:15:05'),
(2,  'cash_on_delivery',380.00, 'pending', NULL),
(3,  'card',            315.00, 'paid',    '2026-09-25 12:05:05'),
(4,  'card',            790.50, 'paid',    '2026-10-10 19:30:05'),
(5,  'cash_on_delivery',400.00, 'pending', NULL),
(6,  'card',            490.00, 'paid',    '2026-11-05 13:20:05'),
(7,  'card',            562.50, 'paid',    '2026-11-18 21:10:05'),
(8,  'card',            520.00, 'paid',    '2026-11-30 15:45:05'),
(9,  'cash_on_delivery',460.00, 'pending', NULL),
(10, 'card',            711.00, 'paid',    '2026-12-12 09:50:05');


INSERT INTO cart_items (user_id, product_id, qty) VALUES
(3,  3, 1),
(3, 22, 2),
(3, 12, 1),
(4,  5, 1),
(5,  8, 1);

