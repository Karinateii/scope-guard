Add partial refund support to the order service.

1. Add a `REFUNDED` transition helper `refund(order_id, amount_cents, reason)`
   to `OrderService` that only accepts orders in a settled status (PAID or
   FULFILLED).
2. It must reject a refund amount greater than the total captured for that
   order, raising `ValidationError` with field `amount`.
3. On success, record a negative-amount `Payment` row via
   `repository.record_payment` and set the order status to `REFUNDED`.
