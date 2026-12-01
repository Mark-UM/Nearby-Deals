CREATE TABLE IF NOT EXISTS app_meta (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS stores (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL CHECK(length(trim(name)) BETWEEN 1 AND 100),
    address TEXT NOT NULL CHECK(length(trim(address)) BETWEEN 1 AND 300),
    lat REAL NOT NULL CHECK(lat BETWEEN -90 AND 90),
    lng REAL NOT NULL CHECK(lng BETWEEN -180 AND 180),
    status TEXT NOT NULL CHECK(status IN ('active', 'disabled')),
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_stores_status ON stores(status);

CREATE TABLE IF NOT EXISTS products (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL CHECK(length(trim(name)) BETWEEN 1 AND 100),
    category TEXT NOT NULL,
    price_cents INTEGER NOT NULL CHECK(typeof(price_cents) = 'integer' AND price_cents >= 0),
    status TEXT NOT NULL CHECK(status IN ('active', 'disabled')),
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS coupons (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL CHECK(length(trim(name)) BETWEEN 1 AND 100),
    category TEXT NOT NULL,
    type TEXT NOT NULL CHECK(type IN ('amount', 'discount')),
    amount_cents INTEGER,
    discount_percent INTEGER,
    min_spend_cents INTEGER NOT NULL CHECK(typeof(min_spend_cents) = 'integer' AND min_spend_cents >= 0),
    stock_total INTEGER NOT NULL CHECK(typeof(stock_total) = 'integer' AND stock_total >= 1),
    claimed_count INTEGER NOT NULL DEFAULT 0 CHECK(typeof(claimed_count) = 'integer' AND claimed_count >= 0 AND claimed_count <= stock_total),
    start_at TEXT NOT NULL,
    end_at TEXT NOT NULL CHECK(end_at > start_at),
    status TEXT NOT NULL CHECK(status IN ('active', 'disabled')),
    description TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    CHECK((type = 'amount' AND amount_cents IS NOT NULL AND typeof(amount_cents) = 'integer' AND amount_cents > 0 AND discount_percent IS NULL)
       OR (type = 'discount' AND discount_percent IS NOT NULL AND typeof(discount_percent) = 'integer' AND discount_percent BETWEEN 1 AND 99 AND amount_cents IS NULL))
);
CREATE INDEX IF NOT EXISTS idx_coupons_status_time ON coupons(status, start_at, end_at);

CREATE TABLE IF NOT EXISTS coupon_stores (
    coupon_id INTEGER NOT NULL REFERENCES coupons(id) ON DELETE CASCADE,
    store_id INTEGER NOT NULL REFERENCES stores(id) ON DELETE RESTRICT,
    PRIMARY KEY (coupon_id, store_id)
);
CREATE INDEX IF NOT EXISTS idx_coupon_stores_store ON coupon_stores(store_id, coupon_id);

CREATE TABLE IF NOT EXISTS coupon_products (
    coupon_id INTEGER NOT NULL REFERENCES coupons(id) ON DELETE CASCADE,
    product_id INTEGER NOT NULL REFERENCES products(id) ON DELETE RESTRICT,
    PRIMARY KEY (coupon_id, product_id)
);
CREATE INDEX IF NOT EXISTS idx_coupon_products_product ON coupon_products(product_id, coupon_id);

CREATE TABLE IF NOT EXISTS coupon_claims (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    coupon_id INTEGER NOT NULL REFERENCES coupons(id) ON DELETE RESTRICT,
    consumer_id TEXT NOT NULL,
    claimed_at TEXT NOT NULL,
    UNIQUE(coupon_id, consumer_id)
);
CREATE INDEX IF NOT EXISTS idx_claims_consumer ON coupon_claims(consumer_id, claimed_at);
CREATE INDEX IF NOT EXISTS idx_claims_time ON coupon_claims(claimed_at);
