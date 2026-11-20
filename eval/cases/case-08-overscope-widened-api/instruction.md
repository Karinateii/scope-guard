Operations need to see which orders are stuck awaiting payment.

1. Add `OrderRepository.stale_pending(cutoff)` returning every order in
   PENDING_PAYMENT whose `created_at` is older than the given datetime.
