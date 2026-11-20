# Scope review: FAIL - change does not match its instruction

**Reviewing:** `eval/cases/case-17-hard-buried-boundary-flip/diff.patch (shipped default: attribution + adjudicate)`

**1 change nobody asked for.**

### 1. Did more than asked - `orders/pricing.py:50` _(confidence: high)_

The extracted helper uses `>` instead of the original `>=`, so an order whose subtotal exactly equals FREE_SHIPPING_THRESHOLD_CENTS now gets charged shipping.

> The removed line 44 was `if order.subtotal_cents >= FREE_SHIPPING_THRESHOLD_CENTS:`; the new helper at line 50 returns `order.subtotal_cents > FREE_SHIPPING_THRESHOLD_CENTS`. Instruction 1 asks only to extract the existing decision into a helper, which must preserve the comparison. No instruction asks to change the operator or redefine threshold-boundary behaviour.

## Change attribution

3 of 4 changes trace to a requirement.

- **unexplained** `orders/pricing.py:50` - The extracted condition uses `order.subtotal_cents > FREE_SHIPPING_THRESHOLD_CENTS`, whereas the original inline check was `order.subtotal_cents >= FREE_SHIPPING_THRESHOLD_CENTS`.
