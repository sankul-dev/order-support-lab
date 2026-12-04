-- =====================================================================
-- L2 data validation queries (read-only, SELECT only)
-- Run as:  psql -h localhost -U support_readonly -d orders -f support/sql/validation_queries.sql
-- Rule: L2 investigates with SELECT. Data fixes go to L3 / DBA through a change request.
-- =====================================================================

-- 1. Health overview: how many orders in each status?
SELECT status, COUNT(*) AS orders, SUM(amount) AS total_amount
FROM orders
GROUP BY status
ORDER BY orders DESC;

-- 2. Stuck orders: PENDING for more than 24 hours
SELECT id, customer_name, amount, created_at,
       now() - created_at AS age
FROM orders
WHERE status = 'PENDING'
  AND created_at < now() - interval '24 hours'
ORDER BY created_at;

-- 3. Order says PAID/SHIPPED/DELIVERED but there is no successful payment
SELECT o.id, o.customer_name, o.status, o.amount
FROM orders o
WHERE o.status IN ('PAID', 'SHIPPED', 'DELIVERED')
  AND NOT EXISTS (SELECT 1 FROM payments p
                  WHERE p.order_id = o.id AND p.status = 'SUCCESS');

-- 4. Payment succeeded but the order was never updated (sync problem)
SELECT o.id, o.status AS order_status, p.status AS payment_status, p.created_at AS paid_at
FROM orders o
JOIN payments p ON p.order_id = o.id
WHERE p.status = 'SUCCESS'
  AND o.status IN ('PENDING', 'PAYMENT_FAILED');

-- 5. Payment amount does not match order amount
SELECT o.id, o.amount AS order_amount, p.amount AS paid_amount,
       p.amount - o.amount AS difference
FROM orders o
JOIN payments p ON p.order_id = o.id AND p.status = 'SUCCESS'
WHERE p.amount <> o.amount;

-- 6. Possible duplicate orders: same customer + product + amount within 1 hour
SELECT a.id AS first_order, b.id AS second_order, a.customer_name, a.product, a.amount,
       b.created_at - a.created_at AS gap
FROM orders a
JOIN orders b ON a.customer_name = b.customer_name
             AND a.product = b.product
             AND a.amount = b.amount
             AND a.id < b.id
             AND b.created_at - a.created_at < interval '1 hour';

-- 7. Payment failures in the last 24 hours, grouped by error
SELECT error_code, COUNT(*) AS failures
FROM payments
WHERE status = 'FAILED'
  AND created_at > now() - interval '24 hours'
GROUP BY error_code
ORDER BY failures DESC;

-- 8. Full story of one order (replace 9 with the order id from the ticket)
SELECT o.id, o.status, o.amount, o.created_at, o.updated_at,
       p.id AS payment_id, p.status AS payment_status, p.amount AS payment_amount,
       p.error_code, p.created_at AS payment_time
FROM orders o
LEFT JOIN payments p ON p.order_id = o.id
WHERE o.id = 9
ORDER BY p.created_at;
