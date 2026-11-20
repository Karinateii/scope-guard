Cancelling an order should release any authorised-but-uncaptured payment.

1. In `OrderService.cancel`, after the transition check, void every recorded
   payment for the order that is not captured, by calling
   `self.payment_gateway.void(payment_id)`.
2. If the gateway raises, catch it and re-raise as `PaymentDeclined` with the
   original message, so callers see one exception type.
3. Only change the order status once the voids have succeeded.
