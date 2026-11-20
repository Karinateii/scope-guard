`mark_paid` should record who triggered the payment.

1. Add an optional `actor: Optional[str] = None` parameter to
   `Order.mark_paid`.
2. When provided, append "paid by <actor>" to `Order.notes`, preserving any
   existing note text.
