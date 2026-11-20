Payments must not be attempted in a currency the gateway cannot settle.

1. Add a module-level `GATEWAY_CURRENCIES` frozenset in `orders/validation.py`
   containing USD and EUR only.
2. Add `validate_payable(order)` in the same module that raises
   `ValidationError` with field `currency` when the order currency is not in
   that set.
3. Call it from `OrderService.pay` before computing the total.
