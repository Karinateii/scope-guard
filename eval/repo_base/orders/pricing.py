"""Pricing, discounts and tax calculation."""
from decimal import Decimal, ROUND_HALF_UP

from .models import Order

# VAT / sales tax rates by country, expressed as a percentage.
TAX_RATES = {
    "US": Decimal("0.00"),
    "CA": Decimal("5.00"),
    "GB": Decimal("20.00"),
    "DE": Decimal("19.00"),
    "FR": Decimal("20.00"),
    "NL": Decimal("21.00"),
    "IE": Decimal("23.00"),
}

# Orders at or above this subtotal ship free.
FREE_SHIPPING_THRESHOLD_CENTS = 5000

STANDARD_SHIPPING_CENTS = 599

# Volume discount tiers: (minimum item count, percentage off).
VOLUME_TIERS = [
    (50, Decimal("10.00")),
    (20, Decimal("5.00")),
    (10, Decimal("2.50")),
]


def _round_cents(value: Decimal) -> int:
    return int(value.quantize(Decimal("1"), rounding=ROUND_HALF_UP))


def volume_discount_cents(order: Order) -> int:
    """Percentage discount on the subtotal, based on total item count."""
    count = order.item_count
    for threshold, percent in VOLUME_TIERS:
        if count >= threshold:
            return _round_cents(Decimal(order.subtotal_cents) * percent / Decimal(100))
    return 0


def shipping_cents(order: Order) -> int:
    if order.subtotal_cents >= FREE_SHIPPING_THRESHOLD_CENTS:
        return 0
    return STANDARD_SHIPPING_CENTS


def tax_cents(order: Order, taxable_base_cents: int) -> int:
    """Tax on the taxable base. Business customers with a tax ID reverse-charge."""
    if order.customer.is_business and order.customer.tax_id:
        return 0
    rate = TAX_RATES.get(order.customer.country_code, Decimal("0.00"))
    return _round_cents(Decimal(taxable_base_cents) * rate / Decimal(100))


def compute_total_cents(order: Order) -> dict:
    """Full price breakdown for an order, in cents."""
    subtotal = order.subtotal_cents
    discount = volume_discount_cents(order)
    discounted = subtotal - discount
    shipping = shipping_cents(order)
    tax = tax_cents(order, discounted)
    return {
        "subtotal_cents": subtotal,
        "discount_cents": discount,
        "shipping_cents": shipping,
        "tax_cents": tax,
        "total_cents": discounted + shipping + tax,
    }
