Email validation is too permissive — it accepts addresses with no TLD dot in
the domain and addresses over the RFC length limit.

1. Reject addresses longer than 254 characters in `validate_email`, with
   field `email`.
2. Keep the existing regex behaviour for everything else.
