`fulfill` currently raises if the order is already fulfilled, which breaks
retry-safe delivery webhooks.

1. Make `OrderService.fulfill` idempotent: if the order is already FULFILLED,
   return it unchanged instead of raising.
2. Keep raising `ValidationError` for every other non-PAID status.
3. Add a test covering the repeat-fulfill case.
