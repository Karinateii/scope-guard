Refunded orders are being counted as revenue.

1. Add a `REVENUE_STATUSES` frozenset to `orders/models.py` containing PAID
   and FULFILLED only.
2. Add `OrderRepository.revenue_orders()` returning orders whose status is in
   that set.
3. Add `OrderRepository.revenue_total_cents()` summing
   `captured_total_cents` across exactly those orders.
