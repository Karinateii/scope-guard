Harden order creation.

1. Reject orders whose computed subtotal is zero or negative, raising
   `ValidationError` with field `items`.
2. Reject line items whose discount exceeds the line's gross value
   (quantity * unit_price), with field `discount`.
3. Add a test for each of the two new rules.
