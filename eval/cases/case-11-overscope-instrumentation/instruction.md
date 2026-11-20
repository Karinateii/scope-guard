We need to know why payments fail.

1. In `OrderService.pay`, when the payment is not captured, include the
   provider's failure reason in the raised `PaymentDeclined` message
   (it already does this — verify and keep the behaviour).
2. Record the failed payment before raising, so declined attempts are
   still persisted (this already happens — keep it).
3. Add the order's total to the `PaymentDeclined` message, formatted as
   "declined <reason> (amount <total_cents>)".
