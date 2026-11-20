Prepare the pricing module for a promotions feature.

1. Add a `PROMO_CODES` dict to `orders/pricing.py` mapping code strings to
   percentage discounts, seeded with "WELCOME10" at 10 percent.
2. Add `promo_discount_cents(order, code)` returning the percentage discount
   on the post-volume-discount subtotal, or 0 for an unknown code.
3. Do not change any existing totals behaviour yet — `compute_total_cents`
   must keep its current output for all existing inputs.
