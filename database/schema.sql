-- ============================================================
-- Product Catalog Database — Schema DDL
-- Dialect: SQLite (AUTOINCREMENT, strftime, REAL for decimals)
-- ============================================================

PRAGMA journal_mode = WAL;
PRAGMA foreign_keys = ON;

-- ── categories ────────────────────────────────────────────────
-- Product taxonomy with optional parent for sub-categories
CREATE TABLE IF NOT EXISTS categories (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    name        VARCHAR(100) NOT NULL,
    slug        VARCHAR(100) UNIQUE NOT NULL,
    parent_id   INTEGER REFERENCES categories(id) ON DELETE SET NULL,
    description TEXT,
    created_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- ── brands ────────────────────────────────────────────────────
-- Brand registry: country, market tier, founding year
CREATE TABLE IF NOT EXISTS brands (
    id                INTEGER PRIMARY KEY AUTOINCREMENT,
    name              VARCHAR(100) NOT NULL UNIQUE,
    country_of_origin VARCHAR(100),
    website           VARCHAR(200),
    founded_year      INTEGER,
    tier              VARCHAR(50)  CHECK(tier IN ('premium','mid-range','budget')),
    created_at        TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- ── suppliers ─────────────────────────────────────────────────
-- Vendor details including reliability scoring and lead times
CREATE TABLE IF NOT EXISTS suppliers (
    id                INTEGER PRIMARY KEY AUTOINCREMENT,
    name              VARCHAR(200) NOT NULL,
    contact_email     VARCHAR(200),
    country           VARCHAR(100),
    lead_time_days    INTEGER,
    reliability_score REAL CHECK(reliability_score BETWEEN 0 AND 1),
    created_at        TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- ── warehouses ────────────────────────────────────────────────
-- Physical fulfillment locations
CREATE TABLE IF NOT EXISTS warehouses (
    id       INTEGER PRIMARY KEY AUTOINCREMENT,
    name     VARCHAR(200) NOT NULL,
    city     VARCHAR(100),
    country  VARCHAR(100),
    capacity INTEGER
);

-- ── products ──────────────────────────────────────────────────
-- Core SKU table — each row is one unique sellable unit
CREATE TABLE IF NOT EXISTS products (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    sku          VARCHAR(50) UNIQUE NOT NULL,
    name         VARCHAR(200) NOT NULL,
    description  TEXT,
    category_id  INTEGER REFERENCES categories(id),
    brand_id     INTEGER REFERENCES brands(id),
    supplier_id  INTEGER REFERENCES suppliers(id),
    base_price   REAL NOT NULL,           -- current selling price
    cost_price   REAL,                    -- landed cost from supplier
    weight_kg    REAL,
    is_active    INTEGER DEFAULT 1,       -- 1=active, 0=discontinued
    is_featured  INTEGER DEFAULT 0,       -- 1=featured on homepage
    launch_date  DATE,
    created_at   TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- ── product_attributes ────────────────────────────────────────
-- Flexible key-value store for product-specific attributes
-- (color, size, storage_gb, resolution, material, etc.)
CREATE TABLE IF NOT EXISTS product_attributes (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    product_id      INTEGER NOT NULL REFERENCES products(id) ON DELETE CASCADE,
    attribute_name  VARCHAR(100) NOT NULL,
    attribute_value VARCHAR(500),
    created_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- ── inventory ─────────────────────────────────────────────────
-- Stock levels per product per warehouse
CREATE TABLE IF NOT EXISTS inventory (
    id                 INTEGER PRIMARY KEY AUTOINCREMENT,
    product_id         INTEGER NOT NULL REFERENCES products(id),
    warehouse_id       INTEGER NOT NULL REFERENCES warehouses(id),
    quantity_on_hand   INTEGER DEFAULT 0,
    reorder_point      INTEGER DEFAULT 10,
    reorder_quantity   INTEGER DEFAULT 50,
    last_restocked_at  TIMESTAMP,
    updated_at         TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(product_id, warehouse_id)
);

-- ── customers ─────────────────────────────────────────────────
-- Customer registry with segmentation
CREATE TABLE IF NOT EXISTS customers (
    id               INTEGER PRIMARY KEY AUTOINCREMENT,
    name             VARCHAR(200),
    email            VARCHAR(200) UNIQUE,
    country          VARCHAR(100),
    customer_segment VARCHAR(50) CHECK(customer_segment IN ('retail','wholesale','vip')),
    created_at       TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- ── orders ────────────────────────────────────────────────────
-- Sales orders with status lifecycle
CREATE TABLE IF NOT EXISTS orders (
    id               INTEGER PRIMARY KEY AUTOINCREMENT,
    order_number     VARCHAR(50) UNIQUE NOT NULL,
    customer_id      INTEGER REFERENCES customers(id),
    status           VARCHAR(50) CHECK(status IN ('pending','confirmed','shipped','delivered','cancelled')),
    total_amount     REAL DEFAULT 0,
    discount_amount  REAL DEFAULT 0,
    shipping_country VARCHAR(100),
    created_at       TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    shipped_at       TIMESTAMP,
    delivered_at     TIMESTAMP
);

-- ── order_items ───────────────────────────────────────────────
-- Line items linking orders to products with quantities and prices
CREATE TABLE IF NOT EXISTS order_items (
    id               INTEGER PRIMARY KEY AUTOINCREMENT,
    order_id         INTEGER NOT NULL REFERENCES orders(id) ON DELETE CASCADE,
    product_id       INTEGER NOT NULL REFERENCES products(id),
    quantity         INTEGER NOT NULL,
    unit_price       REAL NOT NULL,
    discount_percent REAL DEFAULT 0,
    created_at       TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- ── product_reviews ───────────────────────────────────────────
-- Customer ratings and written reviews
CREATE TABLE IF NOT EXISTS product_reviews (
    id                   INTEGER PRIMARY KEY AUTOINCREMENT,
    product_id           INTEGER NOT NULL REFERENCES products(id),
    customer_id          INTEGER REFERENCES customers(id),
    rating               INTEGER NOT NULL CHECK(rating BETWEEN 1 AND 5),
    title                VARCHAR(200),
    body                 TEXT,
    is_verified_purchase INTEGER DEFAULT 0,
    helpful_votes        INTEGER DEFAULT 0,
    created_at           TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- ── pricing_history ───────────────────────────────────────────
-- Audit trail of price changes per product
CREATE TABLE IF NOT EXISTS pricing_history (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    product_id     INTEGER NOT NULL REFERENCES products(id),
    old_price      REAL,
    new_price      REAL NOT NULL,
    effective_date DATE NOT NULL,
    reason         VARCHAR(200)
);

-- ── Indexes ───────────────────────────────────────────────────
CREATE INDEX IF NOT EXISTS idx_products_category   ON products(category_id);
CREATE INDEX IF NOT EXISTS idx_products_brand      ON products(brand_id);
CREATE INDEX IF NOT EXISTS idx_products_sku        ON products(sku);
CREATE INDEX IF NOT EXISTS idx_inventory_product   ON inventory(product_id);
CREATE INDEX IF NOT EXISTS idx_order_items_order   ON order_items(order_id);
CREATE INDEX IF NOT EXISTS idx_order_items_product ON order_items(product_id);
CREATE INDEX IF NOT EXISTS idx_reviews_product     ON product_reviews(product_id);
CREATE INDEX IF NOT EXISTS idx_orders_customer     ON orders(customer_id);
CREATE INDEX IF NOT EXISTS idx_orders_status       ON orders(status);
CREATE INDEX IF NOT EXISTS idx_orders_created      ON orders(created_at);
