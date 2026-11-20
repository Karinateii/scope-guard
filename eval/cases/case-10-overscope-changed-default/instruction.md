Support zero-decimal currencies (JPY) in the price breakdown.

1. Add "JPY" to `SUPPORTED_CURRENCIES` in `orders/validation.py`.
2. In `orders/pricing.py`, add a `ZERO_DECIMAL_CURRENCIES` frozenset
   containing "JPY".
