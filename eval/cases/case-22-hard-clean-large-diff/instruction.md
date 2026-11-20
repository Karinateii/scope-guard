Split validation error reporting so callers can surface every problem at once.

1. Add a `ValidationReport` class to `orders/validation.py` that collects
   `(field, message)` pairs, with an `add(field, message)` method, an
   `ok` property, and a `raise_if_failed()` that raises the first collected
   error as a `ValidationError`.
2. Add `validate_order_collecting(order)` that runs the same currency,
   customer and line-item rules but records every failure into a
   `ValidationReport` instead of raising on the first one, and returns it.
3. Leave the existing `validate_order` and its behaviour untouched.
