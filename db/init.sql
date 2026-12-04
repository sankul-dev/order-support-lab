-- =====================================================================
-- Order Support Lab - database schema + seed data
-- Runs automatically the first time the Postgres container starts.
-- The seed data contains some deliberate data problems for practice
-- (see support/sql/validation_queries.sql).
-- =====================================================================

CREATE TABLE IF NOT EXISTS orders (
    id            BIGSERIAL PRIMARY KEY,
    customer_name VARCHAR(100)  NOT NULL,
    product       VARCHAR(100)  NOT NULL,
    quantity      INTEGER       NOT NULL CHECK (quantity > 0),
    amount        NUMERIC(10,2) NOT NULL CHECK (amount > 0),
    status        VARCHAR(20)   NOT NULL DEFAULT 'PENDING',
    created_at    TIMESTAMPTZ   NOT NULL DEFAULT now(),
    updated_at    TIMESTAMPTZ   NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS payments (
    id         BIGSERIAL PRIMARY KEY,
    order_id   BIGINT        NOT NULL REFERENCES orders(id),
    provider   VARCHAR(30)   NOT NULL,
    status     VARCHAR(20)   NOT NULL,          -- SUCCESS / FAILED
    amount     NUMERIC(10,2) NOT NULL,
    error_code VARCHAR(50),
    created_at TIMESTAMPTZ   NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_orders_status   ON orders(status);
CREATE INDEX IF NOT EXISTS idx_payments_order  ON payments(order_id);

-- ---------- seed orders (times are relative, so the data always looks "current") ----------
INSERT INTO orders (customer_name, product, quantity, amount, status, created_at, updated_at) VALUES
 ('Asha Kulkarni',   'Pressure Sensor PS-200', 2,  998.00, 'DELIVERED',      now()-interval '9 days',   now()-interval '6 days'),
 ('Ravi Deshmukh',   'Flow Valve FV-10',       1,  450.00, 'SHIPPED',        now()-interval '3 days',   now()-interval '2 days'),
 ('Meera Iyer',      'PLC Module X1',          1, 7200.00, 'PAID',           now()-interval '1 day',    now()-interval '23 hours'),
 ('Jonas Weber',     'Temperature Probe T5',   4,  640.00, 'PENDING',        now()-interval '20 minutes', now()-interval '20 minutes'),
 ('Lena Fischer',    'Servo Motor SM-3',       1, 3100.00, 'PAYMENT_FAILED', now()-interval '5 hours',  now()-interval '5 hours'),
 ('Karan Shah',      'Pressure Sensor PS-200', 1,  499.00, 'PENDING',        now()-interval '2 days',   now()-interval '2 days'),   -- stuck > 24h
 ('Priya Nair',      'Cable Kit CK-50',        10, 250.00, 'PENDING',        now()-interval '30 hours', now()-interval '30 hours'), -- stuck > 24h
 ('Marco Rossi',     'HMI Panel 7in',          1, 5400.00, 'PAID',           now()-interval '6 hours',  now()-interval '6 hours'),  -- PAID, no payment row
 ('Sofia Keller',    'Flow Valve FV-10',       2,  900.00, 'PENDING',        now()-interval '4 hours',  now()-interval '4 hours'),  -- payment SUCCESS, order still PENDING
 ('Amit Joshi',      'PLC Module X1',          1, 7200.00, 'SHIPPED',        now()-interval '4 days',   now()-interval '3 days'),   -- payment amount mismatch
 ('Anna Schmid',     'Temperature Probe T5',   1,  160.00, 'CANCELLED',      now()-interval '7 days',   now()-interval '7 days'),
 ('Vikram Rao',      'Servo Motor SM-3',       2, 6200.00, 'DELIVERED',      now()-interval '12 days',  now()-interval '8 days'),
 ('Neha Gupta',      'Cable Kit CK-50',        5,  125.00, 'PAID',           now()-interval '2 hours',  now()-interval '2 hours'),
 ('Lukas Brunner',   'HMI Panel 7in',          1, 5400.00, 'PAYMENT_FAILED', now()-interval '1 hour',   now()-interval '1 hour'),
 ('Lukas Brunner',   'HMI Panel 7in',          1, 5400.00, 'PENDING',        now()-interval '55 minutes', now()-interval '55 minutes'); -- possible duplicate

-- ---------- seed payments ----------
INSERT INTO payments (order_id, provider, status, amount, error_code, created_at) VALUES
 (1,  'MockPay', 'SUCCESS',  998.00, NULL,              now()-interval '9 days'),
 (2,  'MockPay', 'SUCCESS',  450.00, NULL,              now()-interval '3 days'),
 (3,  'MockPay', 'SUCCESS', 7200.00, NULL,              now()-interval '23 hours'),
 (5,  'MockPay', 'FAILED',  3100.00, 'GATEWAY_TIMEOUT', now()-interval '5 hours'),
 (9,  'MockPay', 'SUCCESS',  900.00, NULL,              now()-interval '4 hours'),
 (10, 'MockPay', 'SUCCESS', 6200.00, NULL,              now()-interval '4 days'),
 (12, 'MockPay', 'SUCCESS', 6200.00, NULL,              now()-interval '12 days'),
 (13, 'MockPay', 'SUCCESS',  125.00, NULL,              now()-interval '2 hours'),
 (14, 'MockPay', 'FAILED',  5400.00, 'CARD_DECLINED',   now()-interval '1 hour');

-- ---------- read-only user for support (L2 can look, not change) ----------
DO $$
BEGIN
  IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'support_readonly') THEN
    CREATE ROLE support_readonly LOGIN PASSWORD 'readonly123';
  END IF;
END $$;
GRANT CONNECT ON DATABASE orders TO support_readonly;
GRANT USAGE ON SCHEMA public TO support_readonly;
GRANT SELECT ON ALL TABLES IN SCHEMA public TO support_readonly;
