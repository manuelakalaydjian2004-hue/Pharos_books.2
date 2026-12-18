-- upgrade_add_images.sql
-- One-time upgrade for databases created with an older database_DDL.sql:
-- adds the image_path column to products (book cover photos feature).
--
-- Run it as root on the existing database, then (optionally) load cover
-- paths for the 24 demo books with the UPDATE statements at the bottom.
--
--   mysql -u root -p pharos_books < upgrade_add_images.sql
--
-- A fresh import of database_DDL.sql + database_DML.sql already contains
-- the column, so this script is NOT needed on a fresh install.

USE pharos_books;

ALTER TABLE products
    ADD COLUMN image_path VARCHAR(255) NULL AFTER is_active;

-- Cover images shipped with the project (website/static/covers/p<id>.jpg).
-- Comment this block out if you uploaded your own photos and only want
-- the column itself.
UPDATE products SET image_path = 'covers/p1.jpg'  WHERE product_id = 1;
UPDATE products SET image_path = 'covers/p2.jpg'  WHERE product_id = 2;
UPDATE products SET image_path = 'covers/p3.jpg'  WHERE product_id = 3;
UPDATE products SET image_path = 'covers/p4.jpg'  WHERE product_id = 4;
UPDATE products SET image_path = 'covers/p5.jpg'  WHERE product_id = 5;
UPDATE products SET image_path = 'covers/p6.jpg'  WHERE product_id = 6;
UPDATE products SET image_path = 'covers/p7.jpg'  WHERE product_id = 7;
UPDATE products SET image_path = 'covers/p8.jpg'  WHERE product_id = 8;
UPDATE products SET image_path = 'covers/p9.jpg'  WHERE product_id = 9;
UPDATE products SET image_path = 'covers/p10.jpg' WHERE product_id = 10;
UPDATE products SET image_path = 'covers/p11.jpg' WHERE product_id = 11;
UPDATE products SET image_path = 'covers/p12.jpg' WHERE product_id = 12;
UPDATE products SET image_path = 'covers/p13.jpg' WHERE product_id = 13;
UPDATE products SET image_path = 'covers/p14.jpg' WHERE product_id = 14;
UPDATE products SET image_path = 'covers/p15.jpg' WHERE product_id = 15;
UPDATE products SET image_path = 'covers/p16.jpg' WHERE product_id = 16;
UPDATE products SET image_path = 'covers/p17.jpg' WHERE product_id = 17;
UPDATE products SET image_path = 'covers/p18.jpg' WHERE product_id = 18;
UPDATE products SET image_path = 'covers/p19.jpg' WHERE product_id = 19;
UPDATE products SET image_path = 'covers/p20.jpg' WHERE product_id = 20;
UPDATE products SET image_path = 'covers/p21.jpg' WHERE product_id = 21;
UPDATE products SET image_path = 'covers/p22.jpg' WHERE product_id = 22;
UPDATE products SET image_path = 'covers/p23.jpg' WHERE product_id = 23;
UPDATE products SET image_path = 'covers/p24.jpg' WHERE product_id = 24;
