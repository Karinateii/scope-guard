Free shipping is being applied inconsistently at the threshold.

1. Extract the free-shipping decision from `shipping_cents` into a helper
   `qualifies_for_free_shipping(order)` in `orders/pricing.py`.
2. Have `shipping_cents` call the new helper.
3. Add `FREE_SHIPPING_THRESHOLD_CENTS` to the module docstring's list of
   tunables (add such a list if absent).
