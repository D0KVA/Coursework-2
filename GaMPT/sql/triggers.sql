-- ============================================================================
-- ТРИГГЕРЫ ДЛЯ GaMPT
-- ============================================================================
-- Логирование изменений товаров в ProductChangesLog при INSERT/UPDATE/DELETE

-- Функция триггера для INSERT
CREATE OR REPLACE FUNCTION tr_product_after_insert()
RETURNS TRIGGER AS $$
BEGIN
    INSERT INTO "ProductChangesLog" ("ProductID", change_type, changed_at)
    VALUES (NEW.id_product, 'INSERT', NOW());
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- Функция триггера для UPDATE
CREATE OR REPLACE FUNCTION tr_product_after_update()
RETURNS TRIGGER AS $$
BEGIN
    INSERT INTO "ProductChangesLog" ("ProductID", change_type, changed_at)
    VALUES (NEW.id_product, 'UPDATE', NOW());
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- Функция триггера для DELETE (ProductID = NULL, т.к. запись уже удалена)
CREATE OR REPLACE FUNCTION tr_product_after_delete()
RETURNS TRIGGER AS $$
BEGIN
    INSERT INTO "ProductChangesLog" ("ProductID", change_type, changed_at)
    VALUES (NULL, 'DELETE', NOW());
    RETURN OLD;
END;
$$ LANGUAGE plpgsql;

-- Триггеры на таблице Products
DROP TRIGGER IF EXISTS product_after_insert ON "Products";
CREATE TRIGGER product_after_insert
    AFTER INSERT ON "Products"
    FOR EACH ROW EXECUTE PROCEDURE tr_product_after_insert();

DROP TRIGGER IF EXISTS product_after_update ON "Products";
CREATE TRIGGER product_after_update
    AFTER UPDATE ON "Products"
    FOR EACH ROW EXECUTE PROCEDURE tr_product_after_update();

DROP TRIGGER IF EXISTS product_after_delete ON "Products";
CREATE TRIGGER product_after_delete
    AFTER DELETE ON "Products"
    FOR EACH ROW EXECUTE PROCEDURE tr_product_after_delete();
