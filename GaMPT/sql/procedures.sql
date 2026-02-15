-- ============================================================================
-- ХРАНИМЫЕ ПРОЦЕДУРЫ ДЛЯ GaMPT
-- ============================================================================

-- 1. Процедура создания заказа с обновлением остатков
CREATE OR REPLACE FUNCTION create_order_with_items(
    p_user_id INTEGER,
    p_payment_method_id INTEGER,
    p_items JSONB
) RETURNS INTEGER AS $$
DECLARE
    v_order_id INTEGER;
    v_unique_number_id INTEGER;
    v_item JSONB;
    v_product_id INTEGER;
    v_quantity INTEGER;
    v_price DECIMAL(10,2);
    v_available_count INTEGER;
BEGIN
    -- Создаем уникальный номер заказа
    INSERT INTO "UniqueNumbers" (name_unique_number)
    VALUES ((SELECT COALESCE(MAX(name_unique_number), 0) + 1 FROM "UniqueNumbers"))
    RETURNING id_unique_number INTO v_unique_number_id;
    
    -- Создаем заказ
    INSERT INTO "Orders" (
        "User_ID",
        order_date,
        "PaymentMethod_ID",
        "Status_ID",
        "UniqueNumber_ID"
    ) VALUES (
        p_user_id,
        CURRENT_DATE,
        p_payment_method_id,
        1, -- Статус "В обработке"
        v_unique_number_id
    ) RETURNING id_order INTO v_order_id;
    
    -- Обрабатываем каждый товар
    FOR v_item IN SELECT * FROM jsonb_array_elements(p_items)
    LOOP
        v_product_id := (v_item->>'product_id')::INTEGER;
        v_quantity := (v_item->>'quantity')::INTEGER;
        
        -- Проверяем наличие товара
        SELECT count_product, price_product 
        INTO v_available_count, v_price
        FROM "Products"
        WHERE id_product = v_product_id;
        
        IF v_available_count < v_quantity THEN
            RAISE EXCEPTION 'Недостаточно товара на складе. ID: %, Доступно: %, Запрошено: %', 
                v_product_id, v_available_count, v_quantity;
        END IF;
        
        -- Создаем позицию заказа
        INSERT INTO "OrderItems" (
            "Order_ID",
            "Product_ID",
            quantity_order_item,
            price_order_item
        ) VALUES (
            v_order_id,
            v_product_id,
            v_quantity,
            v_price * v_quantity
        );
        
        -- Уменьшаем остаток товара
        UPDATE "Products"
        SET count_product = count_product - v_quantity
        WHERE id_product = v_product_id;
    END LOOP;
    
    RETURN v_order_id;
END;
$$ LANGUAGE plpgsql;


-- 2. Процедура расчета статистики продаж за период
CREATE OR REPLACE FUNCTION calculate_sales_statistics(
    p_start_date DATE,
    p_end_date DATE
) RETURNS TABLE (
    total_orders INTEGER,
    total_revenue DECIMAL(10,2),
    avg_order_value DECIMAL(10,2),
    total_items_sold INTEGER
) AS $$
BEGIN
    RETURN QUERY
    SELECT 
        COUNT(DISTINCT o.id_order)::INTEGER as total_orders,
        COALESCE(SUM(oi.price_order_item), 0)::DECIMAL(10,2) as total_revenue,
        COALESCE(AVG(order_totals.total), 0)::DECIMAL(10,2) as avg_order_value,
        COALESCE(SUM(oi.quantity_order_item), 0)::INTEGER as total_items_sold
    FROM "Orders" o
    LEFT JOIN "OrderItems" oi ON o.id_order = oi."Order_ID"
    LEFT JOIN (
        SELECT "Order_ID", SUM(price_order_item) as total
        FROM "OrderItems"
        GROUP BY "Order_ID"
    ) order_totals ON o.id_order = order_totals."Order_ID"
    WHERE o.order_date BETWEEN p_start_date AND p_end_date;
END;
$$ LANGUAGE plpgsql;


-- 3. Процедура обновления остатков товаров (для поставщика)
CREATE OR REPLACE FUNCTION update_product_stock(
    p_product_id INTEGER,
    p_quantity_change INTEGER,
    p_operation VARCHAR(10)
) RETURNS VOID AS $$
DECLARE
    v_current_stock INTEGER;
BEGIN
    -- Получаем текущий остаток
    SELECT count_product INTO v_current_stock
    FROM "Products"
    WHERE id_product = p_product_id;
    
    IF NOT FOUND THEN
        RAISE EXCEPTION 'Товар с ID % не найден', p_product_id;
    END IF;
    
    -- Обновляем остаток в зависимости от операции
    IF p_operation = 'ADD' THEN
        UPDATE "Products"
        SET count_product = count_product + p_quantity_change
        WHERE id_product = p_product_id;
    ELSIF p_operation = 'REMOVE' THEN
        IF v_current_stock < p_quantity_change THEN
            RAISE EXCEPTION 'Недостаточно товара для списания. Доступно: %, Запрошено: %', 
                v_current_stock, p_quantity_change;
        END IF;
        
        UPDATE "Products"
        SET count_product = count_product - p_quantity_change
        WHERE id_product = p_product_id;
    ELSE
        RAISE EXCEPTION 'Неверная операция: %. Используйте ADD или REMOVE', p_operation;
    END IF;
END;
$$ LANGUAGE plpgsql;


-- 4. Функция получения топ товаров за период
CREATE OR REPLACE FUNCTION get_top_products(
    p_start_date DATE,
    p_end_date DATE,
    p_limit INTEGER DEFAULT 10
) RETURNS TABLE (
    product_id INTEGER,
    product_name VARCHAR,
    platform_name VARCHAR,
    total_sold INTEGER,
    total_revenue DECIMAL(10,2)
) AS $$
BEGIN
    RETURN QUERY
    SELECT 
        p.id_product,
        g.name_game,
        pl.name_platform,
        SUM(oi.quantity_order_item)::INTEGER as total_sold,
        SUM(oi.price_order_item)::DECIMAL(10,2) as total_revenue
    FROM "Products" p
    JOIN "Games" g ON p."Game_ID" = g.id_game
    JOIN "Platforms" pl ON p."Platform_ID" = pl.id_platform
    JOIN "OrderItems" oi ON p.id_product = oi."Product_ID"
    JOIN "Orders" o ON oi."Order_ID" = o.id_order
    WHERE o.order_date BETWEEN p_start_date AND p_end_date
    GROUP BY p.id_product, g.name_game, pl.name_platform
    ORDER BY total_sold DESC
    LIMIT p_limit;
END;
$$ LANGUAGE plpgsql;


-- Примеры использования:
-- SELECT * FROM create_order_with_items(1, 1, '[{"product_id": 1, "quantity": 2}]'::jsonb);
-- SELECT * FROM calculate_sales_statistics('2025-01-01', '2025-12-31');
-- SELECT update_product_stock(1, 10, 'ADD');
-- SELECT * FROM get_top_products('2025-01-01', '2025-12-31', 5);
