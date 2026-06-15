-- Inventory Service Database Schema

CREATE TABLE IF NOT EXISTS products (
    id           SERIAL PRIMARY KEY,
    name         VARCHAR(200) NOT NULL,
    sku          VARCHAR(50)  NOT NULL UNIQUE,
    quantity     INTEGER      NOT NULL DEFAULT 0 CHECK (quantity >= 0),
    price        DECIMAL(10,2) NOT NULL CHECK (price > 0),
    warehouse_id VARCHAR(50)  NOT NULL,
    category     VARCHAR(100),
    description  TEXT,
    created_at   TIMESTAMP    NOT NULL DEFAULT NOW(),
    updated_at   TIMESTAMP    NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS stock_movements (
    id              SERIAL PRIMARY KEY,
    product_id      INTEGER     NOT NULL REFERENCES products(id),
    quantity_change INTEGER     NOT NULL,
    reason          VARCHAR(200) NOT NULL,
    new_quantity    INTEGER     NOT NULL,
    created_at      TIMESTAMP   NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_products_sku          ON products(sku);
CREATE INDEX idx_products_warehouse    ON products(warehouse_id);
CREATE INDEX idx_products_category     ON products(category);
CREATE INDEX idx_stock_movements_product ON stock_movements(product_id);

-- Sample data
INSERT INTO products (name, sku, quantity, price, warehouse_id, category) VALUES
('Laptop Dell XPS 15',    'DELL-XPS-001', 50,  89999.00, 'WH-HYD-01', 'Electronics'),
('Office Chair Ergonomic','CHAIR-ERG-001', 120, 12500.00, 'WH-HYD-01', 'Furniture'),
('A4 Paper Ream 500',     'PAPER-A4-001', 500, 350.00,   'WH-HYD-02', 'Stationery'),
('USB-C Hub 7-Port',      'USB-HUB-001', 200, 2999.00,   'WH-HYD-01', 'Electronics'),
('Whiteboard Marker Set', 'WB-MRK-001',  300, 199.00,    'WH-HYD-02', 'Stationery');
