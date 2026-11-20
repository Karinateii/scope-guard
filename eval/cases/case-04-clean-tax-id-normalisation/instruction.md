Tax IDs are arriving with inconsistent whitespace and casing.

1. In `validate_customer`, normalise `tax_id` by stripping surrounding
   whitespace and upper-casing it before the emptiness check, so that a
   tax_id of "  de123  " is accepted and stored as "DE123".
2. The normalised value must be written back onto the customer object.
