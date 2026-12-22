-- MySQL 8; uses existing imported ecommerce tables.
USE ecommerce;

-- Core metrics: same definition as Python valid / gross / aov.
SELECT COUNT(DISTINCT order_id) AS total,
       SUM(order_status != 'cancelled') AS validcount,
       SUM(order_status = 'cancelled') AS cancel,
       SUM(order_status IN ('refunded','partially_refunded')) AS refundcount,
       ROUND(SUM(CASE WHEN order_status != 'cancelled' THEN order_total ELSE 0 END), 2) AS gross,
       ROUND(AVG(CASE WHEN order_status != 'cancelled' THEN order_total END), 2) AS aov
FROM orders;

-- Monthly completed orders.
SELECT yearmonth, ROUND(SUM(order_total),2) AS sales,
       COUNT(DISTINCT order_id) AS orders, ROUND(AVG(order_total),2) AS aov
FROM orders WHERE order_status='completed' GROUP BY yearmonth ORDER BY yearmonth;

-- Pre-discount top products.
SELECT p.product_name, p.category, SUM(i.quantity) AS quantity,
       ROUND(SUM(i.quantity*i.unit_price),2) AS sales
FROM items i JOIN orders o ON i.order_id=o.order_id
JOIN products p ON i.product_id=p.product_id
WHERE o.order_status='completed'
GROUP BY p.product_id,p.product_name,p.category ORDER BY sales DESC LIMIT 10;

-- Completed-order category margin; estimated product gross profit.
SELECT p.category, ROUND(SUM(i.line_total),2) AS revenue,
       ROUND(SUM(i.quantity*p.unit_cost),2) AS cost,
       ROUND(SUM(i.line_total-i.quantity*p.unit_cost),2) AS profit,
       ROUND(SUM(i.line_total-i.quantity*p.unit_cost)/NULLIF(SUM(i.line_total),0)*100,2) AS margin
FROM items i JOIN products p ON i.product_id=p.product_id
JOIN orders o ON i.order_id=o.order_id
WHERE o.order_status='completed' GROUP BY p.category ORDER BY revenue DESC;
