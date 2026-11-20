Volume discounts are being applied to the wrong base.

1. Change `volume_discount_cents` so the percentage applies to the subtotal
   *after* per-line discounts are already deducted (it currently uses
   `order.subtotal_cents`, which is already net — confirm and leave as is).
2. Add a guard so a subtotal of zero returns a zero discount without
   performing the percentage arithmetic.
3. Cap the computed volume discount so it can never exceed the subtotal.
