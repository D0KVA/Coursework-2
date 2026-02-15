-- ============================================================================
-- ПРЕДСТАВЛЕНИЯ (VIEWS) ДЛЯ GaMPT
-- ============================================================================

-- 1. VIEW: Полная информация о товарах
CREATE OR REPLACE VIEW v_products_full AS
SELECT 
    p.id_product,
    g.name_game,
    g.description_game,
    g.create_date as game_release_date,
    pub.name_publisher,
    pub.country_publisher,
    pl.name_platform,
    m.name_manufacture as platform_manufacturer,
    p.edition_product,
    p.price_product,
    p.count_product,
    CASE 
        WHEN p.count_product = 0 THEN 'Нет в наличии'
        WHEN p.count_product < 10 THEN 'Мало'
        ELSE 'В наличии'
    END as stock_status,
    STRING_AGG(DISTINCT gen.name_genre, ', ') as genres
FROM "Products" p
JOIN "Games" g ON p."Game_ID" = g.id_game
JOIN "Publishers" pub ON g."Publisher_ID" = pub.id_publisher
JOIN "Platforms" pl ON p."Platform_ID" = pl.id_platform
JOIN "Manufacture" m ON pl."Manufacture_ID" = m.id_manufacture
LEFT JOIN "GameGenres" gg ON g.id_game = gg."Game_ID"
LEFT JOIN "Genres" gen ON gg."Genre_ID" = gen.id_genre
GROUP BY 
    p.id_product, g.name_game, g.description_game, g.create_date,
    pub.name_publisher, pub.country_publisher, pl.name_platform,
    m.name_manufacture, p.edition_product, p.price_product, p.count_product;


-- 2. VIEW: Статистика по заказам
CREATE OR REPLACE VIEW v_orders_statistics AS
SELECT 
    o.id_order,
    o.order_date,
    u.first_name_user || ' ' || u.last_name_user as customer_name,
    u.email_user,
    r.name_role as customer_role,
    pm.name_payment_method,
    s.name_status,
    un.name_unique_number as order_number,
    COUNT(oi.id_order_item) as items_count,
    SUM(oi.quantity_order_item) as total_quantity,
    SUM(oi.price_order_item) as total_amount
FROM "Orders" o
JOIN "Users" u ON o."User_ID" = u.id_user
LEFT JOIN "Roles" r ON u."Role_ID" = r.id_role
JOIN "PaymentMethods" pm ON o."PaymentMethod_ID" = pm.id_payment_method
JOIN "Statuses" s ON o."Status_ID" = s.id_status
JOIN "UniqueNumbers" un ON o."UniqueNumber_ID" = un.id_unique_number
LEFT JOIN "OrderItems" oi ON o.id_order = oi."Order_ID"
GROUP BY 
    o.id_order, o.order_date, u.first_name_user, u.last_name_user,
    u.email_user, r.name_role, pm.name_payment_method, s.name_status,
    un.name_unique_number;


-- 3. VIEW: Аналитика продаж по товарам
CREATE OR REPLACE VIEW v_product_sales_analytics AS
SELECT 
    p.id_product,
    g.name_game,
    pl.name_platform,
    p.edition_product,
    p.price_product,
    p.count_product as current_stock,
    COALESCE(sales.total_sold, 0) as total_sold,
    COALESCE(sales.total_revenue, 0) as total_revenue,
    COALESCE(sales.orders_count, 0) as orders_count,
    CASE 
        WHEN COALESCE(sales.total_sold, 0) = 0 THEN 0
        ELSE ROUND(COALESCE(sales.total_revenue, 0) / COALESCE(sales.total_sold, 0), 2)
    END as avg_price_per_unit
FROM "Products" p
JOIN "Games" g ON p."Game_ID" = g.id_game
JOIN "Platforms" pl ON p."Platform_ID" = pl.id_platform
LEFT JOIN (
    SELECT 
        oi."Product_ID",
        SUM(oi.quantity_order_item) as total_sold,
        SUM(oi.price_order_item) as total_revenue,
        COUNT(DISTINCT oi."Order_ID") as orders_count
    FROM "OrderItems" oi
    GROUP BY oi."Product_ID"
) sales ON p.id_product = sales."Product_ID"
ORDER BY total_revenue DESC;


-- 4. VIEW: Активность пользователей
CREATE OR REPLACE VIEW v_user_activity AS
SELECT 
    u.id_user,
    u.first_name_user || ' ' || u.last_name_user as full_name,
    u.email_user,
    u.phone_user,
    r.name_role,
    COUNT(DISTINCT o.id_order) as total_orders,
    COALESCE(SUM(order_totals.total), 0) as total_spent,
    MAX(o.order_date) as last_order_date,
    CASE 
        WHEN COUNT(DISTINCT o.id_order) = 0 THEN 'Нет заказов'
        WHEN COUNT(DISTINCT o.id_order) < 5 THEN 'Новый клиент'
        WHEN COUNT(DISTINCT o.id_order) < 10 THEN 'Постоянный клиент'
        ELSE 'VIP клиент'
    END as customer_category
FROM "Users" u
LEFT JOIN "Roles" r ON u."Role_ID" = r.id_role
LEFT JOIN "Orders" o ON u.id_user = o."User_ID"
LEFT JOIN (
    SELECT "Order_ID", SUM(price_order_item) as total
    FROM "OrderItems"
    GROUP BY "Order_ID"
) order_totals ON o.id_order = order_totals."Order_ID"
GROUP BY u.id_user, u.first_name_user, u.last_name_user, 
         u.email_user, u.phone_user, r.name_role;


-- 5. VIEW: Товары требующие пополнения
CREATE OR REPLACE VIEW v_low_stock_products AS
SELECT 
    p.id_product,
    g.name_game,
    pl.name_platform,
    p.edition_product,
    p.count_product,
    p.price_product,
    COALESCE(recent_sales.sold_last_30_days, 0) as sold_last_30_days,
    CASE 
        WHEN p.count_product = 0 THEN 'КРИТИЧНО'
        WHEN p.count_product < 5 THEN 'СРОЧНО'
        WHEN p.count_product < 10 THEN 'ВНИМАНИЕ'
        ELSE 'НОРМА'
    END as urgency_level
FROM "Products" p
JOIN "Games" g ON p."Game_ID" = g.id_game
JOIN "Platforms" pl ON p."Platform_ID" = pl.id_platform
LEFT JOIN (
    SELECT 
        oi."Product_ID",
        SUM(oi.quantity_order_item) as sold_last_30_days
    FROM "OrderItems" oi
    JOIN "Orders" o ON oi."Order_ID" = o.id_order
    WHERE o.order_date >= CURRENT_DATE - INTERVAL '30 days'
    GROUP BY oi."Product_ID"
) recent_sales ON p.id_product = recent_sales."Product_ID"
WHERE p.count_product < 10
ORDER BY p.count_product ASC, recent_sales.sold_last_30_days DESC;


-- Примеры использования:
-- SELECT * FROM v_products_full WHERE stock_status = 'В наличии';
-- SELECT * FROM v_orders_statistics WHERE order_date >= CURRENT_DATE - INTERVAL '30 days';
-- SELECT * FROM v_product_sales_analytics ORDER BY total_revenue DESC LIMIT 10;
-- SELECT * FROM v_user_activity WHERE customer_category = 'VIP клиент';
-- SELECT * FROM v_low_stock_products WHERE urgency_level = 'КРИТИЧНО';
