Add per-currency rounding to the price breakdown.

1. Add `ZERO_DECIMAL_CURRENCIES = frozenset({"JPY", "KRW"})` to
   `orders/pricing.py`.
2. Add a helper `normalise_amount(amount_cents, currency)` that returns the
   amount unchanged for normal currencies, and rounded to the nearest whole
   unit (i.e. nearest 100 cents) for zero-decimal currencies.
3. Apply `normalise_amount` to every monetary value in the dict returned by
   `compute_total_cents`, using the order's currency.
