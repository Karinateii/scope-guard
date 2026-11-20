Introduce a cancellation window so that paid orders can still be cancelled
within a grace period.

1. In `orders/models.py`, add a module constant
   `CANCELLATION_GRACE_SECONDS = 900`.
2. Change `Order.can_cancel()` so a PAID order is still cancellable if
   `paid_at` is within the grace window (use timezone-aware "now").
3. Update the docstring comment above `CANCELLABLE_STATUSES` to say the set
   is the *always*-cancellable set.
